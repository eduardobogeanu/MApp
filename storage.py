"""
Persistența datelor: citire/scriere în fișiere JSON și export CSV/JSON.

Am ales JSON în loc de o bază de date pentru că:
  * e text simplu, se poate deschide și verifica în orice editor;
  * nu necesită instalări suplimentare (modulul `json` e în biblioteca standard);
  * volumul de date al unei persoane (câteva mii de înregistrări) e mic.

Este singurul modul care atinge fișierele de pe disc. Interfața nu scrie
niciodată direct în fișiere, ci doar apelează funcțiile de aici.
"""

from __future__ import annotations

import csv
import io
import json
import logging
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

import seed_data
from models import Expense, Goal, Meal, Record, Settings

logger = logging.getLogger(__name__)

DATA_DIR = Path(__file__).resolve().parent / "data"
EXPENSES_FILE = "expenses.json"
MEALS_FILE = "meals.json"
GOALS_FILE = "goals.json"
SETTINGS_FILE = "settings.json"


class StorageError(Exception):
    """Eroare la citirea sau scrierea fișierelor de date."""


@dataclass
class AppData:
    """Toate datele aplicației, încărcate o singură dată la fiecare rulare a paginii."""

    expenses: list[Expense]
    meals: list[Meal]
    goals: list[Goal]
    settings: Settings
    # Mesaje pentru utilizator (de ex. înregistrări invalide sărite la încărcare).
    warnings: list[str] = field(default_factory=list)


# --------------------------------------------------------------------------- #
# Operații de bază pe fișiere
# --------------------------------------------------------------------------- #
def _write_json(path: Path, data: object) -> None:
    """Scrie JSON „atomic”: întâi într-un fișier temporar, apoi îl redenumește.

    Dacă programul se oprește în timpul scrierii, fișierul vechi rămâne intact,
    în loc să avem un fișier pe jumătate scris (corupt).
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    temp_path = path.with_suffix(".tmp")
    try:
        with temp_path.open("w", encoding="utf-8") as file:
            json.dump(data, file, ensure_ascii=False, indent=2)
        temp_path.replace(path)
    except OSError as exc:
        raise StorageError(f"Nu am putut salva fișierul {path.name}: {exc}") from exc


def _read_json(path: Path, warnings: list[str]) -> object | None:
    """Citește un fișier JSON. Întoarce None dacă fișierul lipsește sau e corupt.

    Un fișier corupt NU este suprascris: îl redenumim (ex. `expenses.corupt-20250101-1200.json`)
    ca datele să poată fi recuperate manual, și anunțăm utilizatorul.
    """
    if not path.exists():
        return None
    try:
        with path.open("r", encoding="utf-8") as file:
            return json.load(file)
    except json.JSONDecodeError as exc:
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        backup = path.with_name(f"{path.stem}.corupt-{stamp}.json")
        path.replace(backup)
        message = (f"Fișierul {path.name} era corupt ({exc.msg}, linia {exc.lineno}). "
                   f"L-am păstrat ca {backup.name} și am pornit cu o listă goală.")
        logger.warning(message)
        warnings.append(message)
        return None
    except OSError as exc:
        raise StorageError(f"Nu am putut citi fișierul {path.name}: {exc}") from exc


def _load_records(filename: str, record_class: type, warnings: list[str]) -> list:
    """Încarcă o listă de înregistrări și le transformă în obiecte validate.

    O înregistrare invalidă (de ex. sumă negativă introdusă manual în fișier)
    este sărită, dar o raportăm, nu o ignorăm în tăcere.
    """
    raw = _read_json(DATA_DIR / filename, warnings)
    if raw is None:
        return []
    if not isinstance(raw, list):
        warnings.append(f"Fișierul {filename} trebuie să conțină o listă; a fost ignorat.")
        return []

    records = []
    for index, item in enumerate(raw, start=1):
        try:
            records.append(record_class.from_dict(item))
        except (TypeError, ValueError, AttributeError) as exc:
            message = f"{filename}: înregistrarea #{index} a fost sărită ({exc})."
            logger.warning(message)
            warnings.append(message)
    return records


def _save_records(filename: str, records: list[Record]) -> None:
    _write_json(DATA_DIR / filename, [record.to_dict() for record in records])


# --------------------------------------------------------------------------- #
# Funcții publice folosite de aplicație
# --------------------------------------------------------------------------- #
def ensure_data_exists() -> None:
    """La prima rulare (folderul data/ gol), creează fișierele cu date demonstrative."""
    files = [EXPENSES_FILE, MEALS_FILE, GOALS_FILE, SETTINGS_FILE]
    if not any((DATA_DIR / name).exists() for name in files):
        reset_demo_data()


def reset_demo_data() -> None:
    """Suprascrie toate datele cu un set nou de date demonstrative."""
    expenses, meals, goals, settings = seed_data.generate()
    save_expenses(expenses)
    save_meals(meals)
    save_goals(goals)
    save_settings(settings)


def load_all() -> AppData:
    """Încarcă toate datele aplicației (creând datele demo dacă e nevoie)."""
    ensure_data_exists()
    warnings: list[str] = []
    expenses = _load_records(EXPENSES_FILE, Expense, warnings)
    meals = _load_records(MEALS_FILE, Meal, warnings)
    goals = _load_records(GOALS_FILE, Goal, warnings)

    raw_settings = _read_json(DATA_DIR / SETTINGS_FILE, warnings)
    try:
        settings = Settings.from_dict(raw_settings) if isinstance(raw_settings, dict) else Settings()
    except (TypeError, ValueError) as exc:
        warnings.append(f"Setările salvate sunt invalide ({exc}); folosesc valorile implicite.")
        settings = Settings()

    return AppData(expenses, meals, goals, settings, warnings)


def save_expenses(expenses: list[Expense]) -> None:
    _save_records(EXPENSES_FILE, expenses)


def save_meals(meals: list[Meal]) -> None:
    _save_records(MEALS_FILE, meals)


def save_goals(goals: list[Goal]) -> None:
    _save_records(GOALS_FILE, goals)


def save_settings(settings: Settings) -> None:
    _write_json(DATA_DIR / SETTINGS_FILE, settings.to_dict())


# --------------------------------------------------------------------------- #
# Export
# --------------------------------------------------------------------------- #
def records_to_csv(records: list[Record]) -> bytes:
    """Exportă înregistrările ca CSV (bytes, gata de descărcat).

    Folosim codificarea „utf-8-sig” (UTF-8 cu BOM) ca Excel să afișeze
    corect diacriticele (ă, î, ș, ț).
    """
    rows = [record.to_dict() for record in records]
    if not rows:
        return "".encode("utf-8-sig")
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=list(rows[0].keys()))
    writer.writeheader()
    writer.writerows(rows)
    return buffer.getvalue().encode("utf-8-sig")


def records_to_json(records: list[Record]) -> bytes:
    """Exportă înregistrările ca JSON lizibil (indentat, cu diacritice păstrate)."""
    rows = [record.to_dict() for record in records]
    return json.dumps(rows, ensure_ascii=False, indent=2).encode("utf-8")


def full_backup_json(data: AppData) -> bytes:
    """Un singur fișier JSON cu toate datele: util ca backup complet."""
    backup = {
        "exported_at": datetime.now().isoformat(timespec="seconds"),
        "settings": data.settings.to_dict(),
        "expenses": [e.to_dict() for e in data.expenses],
        "meals": [m.to_dict() for m in data.meals],
        "goals": [g.to_dict() for g in data.goals],
    }
    return json.dumps(backup, ensure_ascii=False, indent=2).encode("utf-8")
