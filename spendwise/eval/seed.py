"""Reproducible, date-bounded evaluation expenses and gold operations."""

import random
from dataclasses import asdict, dataclass
from datetime import date, timedelta

SEED = 261031
EVALUATION_TODAY = date(2026, 10, 31)
START_DATE = date(2026, 5, 1)
CATEGORIES = ("Food", "Transport", "Shopping", "Home", "Health", "Travel")
MERCHANTS = (
    "Starbucks",
    "Metro",
    "Fresh Mart",
    "Book House",
    "City Taxi",
    "Local Cafe",
)
DESCRIPTIONS = (
    "Coffee",
    "Chai",
    "Cold brew",
    "Grocery run",
    "Bus ticket",
    "Lunch",
    "Pharmacy",
    "Dinner",
    "Book",
    "Taxi ride",
    "Home supplies",
    "Espresso",
)


@dataclass(frozen=True)
class SeedExpense:
    """One synthetic row; paise is the only money representation."""

    id: str
    amount_minor: int
    description: str
    category: str
    merchant: str
    expense_date: date


def generate_expenses(count: int = 300) -> list[SeedExpense]:
    """Generate stable records whose dates fall within the evaluation window."""
    rng = random.Random(SEED)
    days = (EVALUATION_TODAY - START_DATE).days + 1
    return [
        SeedExpense(
            id=f"eval-{index + 1:04d}",
            amount_minor=rng.randrange(2500, 300001, 25),
            description=DESCRIPTIONS[index % len(DESCRIPTIONS)],
            category=CATEGORIES[
                (index * 7 + rng.randrange(len(CATEGORIES))) % len(CATEGORIES)
            ],
            merchant=MERCHANTS[
                (index * 5 + rng.randrange(len(MERCHANTS))) % len(MERCHANTS)
            ],
            expense_date=START_DATE + timedelta(days=rng.randrange(days)),
        )
        for index in range(count)
    ]


def export_expenses(path: str) -> None:
    """Write reproducible seeded records as newline-delimited JSON."""
    import json
    from pathlib import Path

    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("w", encoding="utf-8") as stream:
        for row in generate_expenses():
            stream.write(
                json.dumps(
                    {**asdict(row), "expense_date": row.expense_date.isoformat()}
                )
                + "\n"
            )
