"""
Modelele de date ale aplicației.

Fiecare tip de înregistrare (cheltuială, masă, obiectiv zilnic) este un
`dataclass`. Validarea se face în `__post_init__`, adică imediat la creare:
un obiect invalid nici nu poate exista, deci restul aplicației poate
presupune că datele primite sunt corecte.
"""

from __future__ import annotations

import datetime as dt
import uuid
from dataclasses import asdict, dataclass, field, fields

# Listele fixe de categorii. Fiind în model (nu în interfață), aceleași valori
# sunt folosite la validare, în formulare, în filtre și în datele demo.
EXPENSE_CATEGORIES = [
    "Alimente",
    "Transport",
    "Locuință",
    "Facturi",
    "Sănătate",
    "Educație",
    "Divertisment",
    "Altele",
]
MEAL_TYPES = ["Mic dejun", "Prânz", "Cină", "Gustare"]
GOAL_CATEGORIES = ["Sănătate", "Sport", "Studiu", "Financiar", "Personal"]

MAX_CALORIES_PER_MEAL = 5000
MAX_TITLE_LENGTH = 100


# --------------------------------------------------------------------------- #
# Funcții ajutătoare
# --------------------------------------------------------------------------- #
def new_id() -> str:
    """Generează un identificator scurt și unic (8 caractere dintr-un UUID)."""
    return uuid.uuid4().hex[:8]


def parse_date(value: dt.date | str) -> dt.date:
    """Acceptă un obiect `date` sau un text ISO 'AAAA-LL-ZZ' și întoarce un `date`.

    În JSON datele calendaristice sunt salvate ca text, deci la citire
    trebuie convertite înapoi.
    """
    if isinstance(value, dt.datetime):
        return value.date()
    if isinstance(value, dt.date):
        return value
    try:
        return dt.date.fromisoformat(str(value))
    except ValueError as exc:
        raise ValueError(f"Dată invalidă: {value!r} (format așteptat AAAA-LL-ZZ).") from exc


def _require_text(value: str, field_name: str) -> str:
    """Curăță spațiile și verifică faptul că textul nu e gol."""
    text = str(value or "").strip()
    if not text:
        raise ValueError(f"Câmpul „{field_name}” nu poate fi gol.")
    if len(text) > MAX_TITLE_LENGTH:
        raise ValueError(f"Câmpul „{field_name}” poate avea cel mult {MAX_TITLE_LENGTH} caractere.")
    return text


# --------------------------------------------------------------------------- #
# Clasă de bază comună pentru înregistrările cu dată
# --------------------------------------------------------------------------- #
class DatedRecord:
    """Conversie comună dict <-> obiect pentru toate înregistrările.

    Am pus-o aici ca să nu repetăm aceleași două metode în trei clase.
    """

    def to_dict(self) -> dict:
        """Transformă obiectul într-un dicționar ușor de salvat în JSON/CSV."""
        data = asdict(self)  # type: ignore[call-overload]
        data["date"] = self.date.isoformat()  # type: ignore[attr-defined]
        return data

    @classmethod
    def from_dict(cls, data: dict):
        """Construiește obiectul dintr-un dicționar citit din fișier.

        Cheile necunoscute sunt ignorate, ca un fișier JSON cu câmpuri în plus
        (de ex. dintr-o versiune viitoare) să nu blocheze aplicația.
        """
        allowed = {f.name for f in fields(cls)}  # type: ignore[arg-type]
        return cls(**{key: value for key, value in data.items() if key in allowed})


# --------------------------------------------------------------------------- #
# Modelele propriu-zise
# --------------------------------------------------------------------------- #
@dataclass
class Expense(DatedRecord):
    """O cheltuială: dată, sumă (lei), categorie și o descriere opțională."""

    date: dt.date
    amount: float
    category: str
    description: str = ""
    id: str = field(default_factory=new_id)

    def __post_init__(self) -> None:
        self.date = parse_date(self.date)
        try:
            self.amount = round(float(self.amount), 2)
        except (TypeError, ValueError) as exc:
            raise ValueError("Suma trebuie să fie un număr.") from exc
        if self.amount <= 0:
            raise ValueError("Suma trebuie să fie mai mare decât 0.")
        if self.category not in EXPENSE_CATEGORIES:
            raise ValueError(f"Categorie necunoscută: {self.category!r}.")
        self.description = str(self.description or "").strip()


@dataclass
class Meal(DatedRecord):
    """O masă: dată, tip (mic dejun, prânz...), descriere și calorii estimate."""

    date: dt.date
    meal_type: str
    description: str
    calories: int = 0
    id: str = field(default_factory=new_id)

    def __post_init__(self) -> None:
        self.date = parse_date(self.date)
        if self.meal_type not in MEAL_TYPES:
            raise ValueError(f"Tip de masă necunoscut: {self.meal_type!r}.")
        self.description = _require_text(self.description, "Descriere")
        try:
            self.calories = int(self.calories)
        except (TypeError, ValueError) as exc:
            raise ValueError("Caloriile trebuie să fie un număr întreg.") from exc
        if not 0 <= self.calories <= MAX_CALORIES_PER_MEAL:
            raise ValueError(f"Caloriile trebuie să fie între 0 și {MAX_CALORIES_PER_MEAL}.")


@dataclass
class Goal(DatedRecord):
    """Un obiectiv zilnic (de ex. „30 min de sport”) bifat sau nu."""

    date: dt.date
    title: str
    category: str
    done: bool = False
    id: str = field(default_factory=new_id)

    def __post_init__(self) -> None:
        self.date = parse_date(self.date)
        self.title = _require_text(self.title, "Obiectiv")
        if self.category not in GOAL_CATEGORIES:
            raise ValueError(f"Categorie de obiectiv necunoscută: {self.category!r}.")
        self.done = bool(self.done)


@dataclass
class Settings:
    """Setările utilizatorului: bugetul lunar și ținta zilnică de calorii."""

    monthly_budget: float = 2500.0
    daily_calorie_target: int = 2000

    def __post_init__(self) -> None:
        try:
            self.monthly_budget = round(float(self.monthly_budget), 2)
            self.daily_calorie_target = int(self.daily_calorie_target)
        except (TypeError, ValueError) as exc:
            raise ValueError("Setările trebuie să fie numerice.") from exc
        if self.monthly_budget <= 0:
            raise ValueError("Bugetul lunar trebuie să fie mai mare decât 0.")
        if not 500 <= self.daily_calorie_target <= 6000:
            raise ValueError("Ținta de calorii trebuie să fie între 500 și 6000.")

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "Settings":
        allowed = {f.name for f in fields(cls)}
        return cls(**{key: value for key, value in data.items() if key in allowed})


# Un „Record” poate fi oricare dintre cele trei tipuri de înregistrări.
# Funcțiile generice din services.py (filtrare, adăugare, ștergere) lucrează cu el.
Record = Expense | Meal | Goal
