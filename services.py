"""
Logica aplicației: filtrare, calcule (totaluri, medii, grupări) și operații CRUD.

Toate funcțiile de aici sunt „pure”: primesc liste de obiecte și întorc
rezultate, fără să citească fișiere și fără să depindă de Streamlit.
Avantaj: pot fi testate ușor (vezi tests/test_services.py) și ar putea fi
refolosite cu altă interfață (consolă, Flask, Tkinter) fără modificări.
"""

from __future__ import annotations

import calendar
import datetime as dt
from collections import defaultdict

from models import Expense, Goal, Meal, Record

# --------------------------------------------------------------------------- #
# Perioade de timp
# --------------------------------------------------------------------------- #
PERIOD_PRESETS = [
    "Luna curentă",
    "Luna trecută",
    "Ultimele 7 zile",
    "Ultimele 30 de zile",
    "Anul curent",
    "Personalizat",
]


def month_bounds(year: int, month: int) -> tuple[dt.date, dt.date]:
    """Prima și ultima zi a unei luni (ține cont de februarie / ani bisecți)."""
    last_day = calendar.monthrange(year, month)[1]
    return dt.date(year, month, 1), dt.date(year, month, last_day)


def period_bounds(preset: str, today: dt.date) -> tuple[dt.date, dt.date]:
    """Transformă o perioadă predefinită („Luna curentă” etc.) în (început, sfârșit)."""
    if preset == "Luna curentă":
        return month_bounds(today.year, today.month)
    if preset == "Luna trecută":
        last_month_end = today.replace(day=1) - dt.timedelta(days=1)
        return month_bounds(last_month_end.year, last_month_end.month)
    if preset == "Ultimele 7 zile":
        return today - dt.timedelta(days=6), today
    if preset == "Ultimele 30 de zile":
        return today - dt.timedelta(days=29), today
    if preset == "Anul curent":
        return dt.date(today.year, 1, 1), dt.date(today.year, 12, 31)
    raise ValueError(f"Perioadă necunoscută: {preset!r}")


def elapsed_days(start: dt.date, end: dt.date, today: dt.date) -> int:
    """Numărul de zile din perioadă care au trecut deja (inclusiv azi).

    Pentru „Luna curentă” pe 10 ale lunii vrem media pe 10 zile, nu pe 30;
    altfel media zilnică ar ieși artificial de mică. Rezultatul e minim 1,
    ca să evităm împărțirea la zero.
    """
    effective_end = min(end, today)
    return max((effective_end - start).days + 1, 1)


# --------------------------------------------------------------------------- #
# Filtrare și sortare (funcționează pentru orice tip de înregistrare)
# --------------------------------------------------------------------------- #
def filter_by_period(records: list[Record], start: dt.date, end: dt.date) -> list[Record]:
    """Păstrează înregistrările cu data între `start` și `end` (inclusiv)."""
    return [record for record in records if start <= record.date <= end]


def filter_by_values(records: list[Record], attribute: str, allowed: list[str]) -> list[Record]:
    """Filtrează după valoarea unui câmp (ex. category, meal_type).

    O listă `allowed` goală înseamnă „fără filtru” (toate valorile).
    """
    if not allowed:
        return list(records)
    return [record for record in records if getattr(record, attribute) in allowed]


def search_text(records: list[Record], query: str, attribute: str = "description") -> list[Record]:
    """Căutare simplă, fără diferență între litere mari și mici."""
    query = query.strip().lower()
    if not query:
        return list(records)
    return [record for record in records if query in getattr(record, attribute).lower()]


def sort_by_date(records: list[Record], newest_first: bool = True) -> list[Record]:
    return sorted(records, key=lambda record: record.date, reverse=newest_first)


# --------------------------------------------------------------------------- #
# Operații CRUD: întorc o listă NOUĂ, nu modifică lista primită
# --------------------------------------------------------------------------- #
def find_record(records: list[Record], record_id: str) -> Record | None:
    return next((record for record in records if record.id == record_id), None)


def add_record(records: list[Record], new_record: Record) -> list[Record]:
    return [*records, new_record]


def update_record(records: list[Record], updated: Record) -> list[Record]:
    """Înlocuiește înregistrarea cu același `id`. Aruncă KeyError dacă nu există."""
    if find_record(records, updated.id) is None:
        raise KeyError(f"Înregistrarea {updated.id} nu există.")
    return [updated if record.id == updated.id else record for record in records]


def delete_record(records: list[Record], record_id: str) -> list[Record]:
    """Șterge înregistrarea cu `id`-ul dat. Aruncă KeyError dacă nu există."""
    if find_record(records, record_id) is None:
        raise KeyError(f"Înregistrarea {record_id} nu există.")
    return [record for record in records if record.id != record_id]


# --------------------------------------------------------------------------- #
# Statistici cheltuieli
# --------------------------------------------------------------------------- #
def total_amount(expenses: list[Expense]) -> float:
    return round(sum(expense.amount for expense in expenses), 2)


def average(total: float, count: int) -> float:
    """Medie sigură: întoarce 0 când nu avem elemente (fără ZeroDivisionError)."""
    return round(total / count, 2) if count else 0.0


def totals_by_category(expenses: list[Expense]) -> dict[str, float]:
    """Suma pe fiecare categorie, ordonată descrescător după sumă."""
    totals: dict[str, float] = defaultdict(float)
    for expense in expenses:
        totals[expense.category] += expense.amount
    return dict(sorted(((k, round(v, 2)) for k, v in totals.items()), key=lambda item: -item[1]))


def totals_by_day(expenses: list[Expense]) -> dict[dt.date, float]:
    """Suma cheltuită în fiecare zi (doar zilele cu cheltuieli), ordonată cronologic."""
    totals: dict[dt.date, float] = defaultdict(float)
    for expense in expenses:
        totals[expense.date] += expense.amount
    return {day: round(totals[day], 2) for day in sorted(totals)}


def largest_expenses(expenses: list[Expense], limit: int = 5) -> list[Expense]:
    return sorted(expenses, key=lambda expense: expense.amount, reverse=True)[:limit]


def budget_usage(spent: float, budget: float) -> float:
    """Procentul din buget consumat (0.0 – 1.0+). Peste 1.0 = buget depășit."""
    return spent / budget if budget > 0 else 0.0


# --------------------------------------------------------------------------- #
# Statistici mese
# --------------------------------------------------------------------------- #
def calories_by_day(meals: list[Meal]) -> dict[dt.date, int]:
    totals: dict[dt.date, int] = defaultdict(int)
    for meal in meals:
        totals[meal.date] += meal.calories
    return {day: totals[day] for day in sorted(totals)}


def average_calories_per_day(meals: list[Meal]) -> float:
    """Media caloriilor calculată doar pe zilele în care s-au notat mese.

    Zilele fără nicio masă notată sunt probabil zile necompletate, nu zile
    în care persoana nu a mâncat, deci nu le includem în medie.
    """
    per_day = calories_by_day(meals)
    return average(sum(per_day.values()), len(per_day))


def days_over_target(meals: list[Meal], target: int) -> int:
    return sum(1 for calories in calories_by_day(meals).values() if calories > target)


def count_by_meal_type(meals: list[Meal]) -> dict[str, int]:
    counts: dict[str, int] = defaultdict(int)
    for meal in meals:
        counts[meal.meal_type] += 1
    return dict(counts)


# --------------------------------------------------------------------------- #
# Statistici obiective
# --------------------------------------------------------------------------- #
def completion_rate(goals: list[Goal]) -> float:
    """Procentul de obiective realizate (0.0 – 1.0)."""
    return sum(goal.done for goal in goals) / len(goals) if goals else 0.0


def goals_progress_by_day(goals: list[Goal]) -> dict[dt.date, tuple[int, int]]:
    """Pentru fiecare zi: (obiective realizate, total obiective)."""
    progress: dict[dt.date, list[int]] = defaultdict(lambda: [0, 0])
    for goal in goals:
        progress[goal.date][0] += int(goal.done)
        progress[goal.date][1] += 1
    return {day: (done, total) for day, (done, total) in sorted(progress.items())}


def current_streak(goals: list[Goal], today: dt.date) -> int:
    """Câte zile la rând (până ieri sau azi) au avut TOATE obiectivele bifate.

    Ziua de azi contează doar dacă e deja completă; dacă nu, încă mai e timp,
    așa că pornim numărătoarea de ieri fără să „rupem” seria.
    """
    progress = goals_progress_by_day(goals)

    def is_complete(day: dt.date) -> bool:
        done, total = progress.get(day, (0, 0))
        return total > 0 and done == total

    day = today if is_complete(today) else today - dt.timedelta(days=1)
    streak = 0
    while is_complete(day):
        streak += 1
        day -= dt.timedelta(days=1)
    return streak
