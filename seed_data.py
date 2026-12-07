"""
Date demonstrative (seed) pentru prima rulare.

Datele sunt generate față de ziua curentă (ultimele ~75 de zile), ca la
prezentare graficele pentru „Luna curentă” să fie mereu pline.
Folosim un generator aleator cu seed fix (`random.Random(42)`), deci
rezultatul e același la fiecare resetare făcută în aceeași zi.
"""

from __future__ import annotations

import datetime as dt
import random

from models import Expense, Goal, Meal, Settings

DEMO_DAYS = 75

# (categorie, descrieri posibile, sumă minimă, sumă maximă, probabilitate pe zi)
_DAILY_EXPENSES = [
    ("Alimente", ["Supermarket", "Piață", "Brutărie", "Cantină"], 12, 95, 0.75),
    ("Transport", ["Abonament STB / bilet", "Taxi", "Benzină", "Bilet tren"], 4, 60, 0.35),
    ("Divertisment", ["Cinema", "Ieșire cu prietenii", "Concert", "Joc video"], 20, 140, 0.12),
    ("Sănătate", ["Farmacie", "Vitamine"], 15, 90, 0.05),
    ("Educație", ["Cărți", "Curs online", "Rechizite", "Printuri"], 10, 120, 0.06),
    ("Altele", ["Cadou", "Haine", "Cosmetice"], 25, 180, 0.07),
]

# Cheltuieli fixe lunare: (zi din lună, categorie, descriere, sumă)
_MONTHLY_EXPENSES = [
    (1, "Locuință", "Chirie cămin", 450.0),
    (5, "Facturi", "Abonament internet", 49.99),
    (5, "Facturi", "Abonament telefon", 35.0),
    (15, "Facturi", "Abonament streaming", 39.99),
]

_MEALS = {
    "Mic dejun": [("Omletă cu pâine", 420), ("Iaurt cu cereale", 350), ("Sandviș cu brânză", 400),
                  ("Ovăz cu fructe", 380)],
    "Prânz": [("Ciorbă și pui cu orez", 750), ("Paste bolognese", 820), ("Salată cu ton", 520),
              ("Meniul zilei la cantină", 700)],
    "Cină": [("Pizza", 900), ("Supă cremă și pâine", 500), ("Pește cu legume", 560),
             ("Tocăniță de legume", 480), ("Burger", 850)],
    "Gustare": [("Măr", 80), ("Baton proteic", 200), ("Nuci", 180), ("Covrig", 250)],
}

_GOALS = [
    ("Sănătate", "Bea 2 litri de apă"),
    ("Sport", "30 de minute de mișcare"),
    ("Studiu", "Recapitulează un curs"),
    ("Studiu", "Lucrează la proiect 1 oră"),
    ("Financiar", "Notează toate cheltuielile"),
    ("Personal", "Citește 20 de pagini"),
    ("Sănătate", "Culcare înainte de 24:00"),
]


def generate(today: dt.date | None = None) -> tuple[list[Expense], list[Meal], list[Goal], Settings]:
    """Întoarce (cheltuieli, mese, obiective, setări) pentru ultimele DEMO_DAYS zile."""
    today = today or dt.date.today()
    rng = random.Random(42)
    expenses: list[Expense] = []
    meals: list[Meal] = []
    goals: list[Goal] = []

    for offset in range(DEMO_DAYS - 1, -1, -1):
        day = today - dt.timedelta(days=offset)

        # Cheltuieli fixe, în ziua lor din lună.
        for day_of_month, category, description, amount in _MONTHLY_EXPENSES:
            if day.day == day_of_month:
                expenses.append(Expense(day, amount, category, description))

        # Cheltuieli variabile: fiecare categorie apare cu o anumită probabilitate.
        for category, descriptions, low, high, probability in _DAILY_EXPENSES:
            if rng.random() < probability:
                amount = round(rng.uniform(low, high), 2)
                expenses.append(Expense(day, amount, category, rng.choice(descriptions)))

        # Mese: trei pe zi, plus o gustare în aproximativ jumătate din zile.
        for meal_type in ("Mic dejun", "Prânz", "Cină"):
            description, calories = rng.choice(_MEALS[meal_type])
            meals.append(Meal(day, meal_type, description, calories + rng.randint(-60, 60)))
        if rng.random() < 0.5:
            description, calories = rng.choice(_MEALS["Gustare"])
            meals.append(Meal(day, "Gustare", description, calories))

        # Obiective: 3 pe zi; cele din trecut sunt realizate în ~70% din cazuri,
        # iar cele de azi rămân nebifate ca să poată fi bifate la demonstrație.
        for category, title in rng.sample(_GOALS, 3):
            done = offset > 0 and rng.random() < 0.7
            goals.append(Goal(day, title, category, done))

    return expenses, meals, goals, Settings()
