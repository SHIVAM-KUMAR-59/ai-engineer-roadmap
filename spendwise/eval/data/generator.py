import calendar
import hashlib
import random
import uuid
from collections import defaultdict
from collections.abc import Iterator
from datetime import date, timedelta
from pathlib import Path
from typing import NotRequired, TypedDict

import yaml

from eval.data.config_models import (
    CatalogConfig,
    DescriptionStyle,
    MerchantConfig,
    PersonaConfig,
    PersonasConfig,
)


class UserRecord(TypedDict):
    id: str
    email: str
    display_name: str
    timezone: str


class CategoryRecord(TypedDict):
    id: str
    user_id: str
    name: str


class ExpenseRecord(TypedDict):
    id: NotRequired[str]
    user_id: str
    amount_minor: int
    description: str
    merchant: str
    category_id: str | None
    spent_on: date
    payment_method: str


class RecurringTruthRecord(TypedDict):
    user_id: str
    merchant: str
    category: str
    amount_minor: int
    month: str
    spent_on: date


class Dataset(TypedDict):
    seed: int
    start_date: date
    end_date: date
    users: list[UserRecord]
    categories: list[CategoryRecord]
    expenses: list[ExpenseRecord]
    recurring_truth: list[RecurringTruthRecord]
    monthly_budgets: dict[str, dict[str, int]]


DateRange = tuple[date, date]

START_DATE = date(2026, 5, 1)
END_DATE = date(2026, 10, 31)

DATA_DIR = Path(__file__).parent

RECURRING_CATEGORIES = {
    "Rent",
    "Utilities",
    "Subscriptions",
}


def load_catalog() -> CatalogConfig:
    path = DATA_DIR / "catalog.yaml"

    with path.open("r", encoding="utf-8") as file:
        data = yaml.safe_load(file)

    return CatalogConfig.model_validate(data)


def load_personas() -> PersonasConfig:
    path = DATA_DIR / "personas.yaml"

    with path.open("r", encoding="utf-8") as file:
        data = yaml.safe_load(file)

    return PersonasConfig.model_validate(data)


def make_rng(seed: int, namespace: str) -> random.Random:
    """Create an independent, reproducible RNG for a namespace."""
    value = f"{seed}:{namespace}".encode()
    digest = hashlib.sha256(value).digest()

    derived_seed = int.from_bytes(digest[:8], byteorder="big")

    return random.Random(derived_seed)


def generate_users(
    personas: PersonasConfig,
    seed: int,
) -> tuple[list[UserRecord], list[CategoryRecord]]:
    users: list[UserRecord] = []
    categories: list[CategoryRecord] = []

    namespace = uuid.NAMESPACE_URL

    for persona in personas.personas:
        user_id = str(
            uuid.uuid5(
                namespace,
                f"spendwise:{seed}:user:{persona.id}",
            )
        )

        users.append(
            {
                "id": user_id,
                "email": persona.email,
                "display_name": persona.name,
                "timezone": persona.timezone,
            }
        )

        for category_name in persona.categories:
            category_id = str(
                uuid.uuid5(
                    namespace,
                    f"spendwise:{seed}:category:{persona.id}:{category_name}",
                )
            )

            categories.append(
                {
                    "id": category_id,
                    "user_id": user_id,
                    "name": category_name,
                }
            )

    return users, categories


def iter_dates(start: date, end: date) -> Iterator[date]:
    if start > end:
        raise ValueError("start must not be after end")

    current = start

    while current <= end:
        yield current
        current += timedelta(days=1)


def sample_daily_count(
    persona: PersonaConfig,
    current_date: date,
    rng: random.Random,
) -> int:
    frequency = persona.frequency

    multiplier = (
        frequency.weekend_multiplier
        if current_date.weekday() >= 5
        else frequency.weekday_multiplier
    )

    if current_date.day == frequency.payday_day:
        multiplier *= frequency.payday_multiplier

    expected = frequency.average_expenses_per_day * multiplier

    if frequency.irregularity:
        expected *= rng.uniform(
            1 - frequency.irregularity,
            1 + frequency.irregularity,
        )

    count = int(expected)

    if rng.random() < expected - count:
        count += 1

    return count


def choose_category(
    persona: PersonaConfig,
    rng: random.Random,
) -> str:
    eligible = {
        name: weight
        for name, weight in persona.category_weights.items()
        if name not in RECURRING_CATEGORIES
    }

    if not eligible:
        raise ValueError(f"Persona {persona.id} has no regular expense categories")

    return rng.choices(
        list(eligible.keys()),
        weights=list(eligible.values()),
        k=1,
    )[0]


def select_user_merchants(
    persona: PersonaConfig,
    catalog: CatalogConfig,
    rng: random.Random,
) -> dict[str, list[MerchantConfig]]:
    selected: dict[str, list[MerchantConfig]] = {}

    for category in catalog.categories:
        if category.name not in persona.categories:
            continue

        merchants = list(category.merchants)

        if not merchants:
            continue

        count = max(
            1,
            round(len(merchants) * persona.catalog_share),
        )

        selected[category.name] = rng.sample(
            merchants,
            min(count, len(merchants)),
        )

    return selected


def choose_merchant(
    category_name: str,
    selected_merchants: dict[str, list[MerchantConfig]],
    rng: random.Random,
) -> MerchantConfig:
    merchants = selected_merchants[category_name]
    return rng.choice(merchants)


def sample_amount(
    merchant: MerchantConfig,
    rng: random.Random,
) -> int:
    amount = rng.triangular(
        merchant.amount.min,
        merchant.amount.max,
        merchant.amount.median,
    )

    return max(1, round(amount))


def make_typo(value: str, rng: random.Random) -> str:
    if len(value) < 3:
        return value

    index = rng.randrange(len(value) - 1)

    return value[:index] + value[index + 1] + value[index] + value[index + 2 :]


def make_abbreviation(value: str) -> str:
    return "".join(word[0] for word in value.split() if word).upper()


def make_mixed_case(value: str, rng: random.Random) -> str:
    return "".join(
        char.upper() if rng.random() < 0.5 else char.lower() for char in value
    )


def render_description(
    merchant: MerchantConfig,
    style: DescriptionStyle,
    rng: random.Random,
    amount_rupees: int | None = None,
    payment_method: str | None = None,
    spent_on: date | None = None,
) -> str:
    name = merchant.name
    aliases = merchant.aliases or []

    alias = rng.choice(aliases) if aliases else name

    activities = [
        "purchase",
        "payment",
        "order",
        "meal",
        "ride",
        "shopping",
        "service",
        "subscription",
    ]

    activity = rng.choice(activities)

    emoji = rng.choice(
        [
            "🍔",
            "☕",
            "🚕",
            "🛍️",
            "💳",
            "🏪",
        ]
    )

    reference = str(rng.randint(100000, 999999))
    short_reference = reference[-4:]

    amount_rupees = (
        amount_rupees if amount_rupees is not None else sample_amount(merchant, rng)
    )

    payment_method = payment_method or rng.choice(merchant.payment_methods)

    time = rng.choice(
        [
            "09:30",
            "12:45",
            "15:20",
            "18:30",
            "21:15",
        ]
    )

    time_of_day = rng.choice(
        [
            "subah",
            "dopahar",
            "shaam",
            "raat",
        ]
    )

    locations = [
        "KIIT Road",
        "Patia",
        "Saheed Nagar",
        "Jaydev Vihar",
        "Chandrasekharpur",
    ]

    cities = [
        "Bhubaneswar",
        "Cuttack",
        "Delhi",
        "Bengaluru",
    ]

    destinations = [
        "home",
        "office",
        "college",
        "market",
    ]

    notes = [
        "personal expense",
        "monthly payment",
        "online transaction",
        "quick purchase",
    ]

    bank_names = [
        "HDFC",
        "SBI",
        "ICICI",
        "Axis",
        "Kotak",
    ]

    values: dict[str, str | int] = {
        "merchant": name,
        "merchant_lower": name.lower(),
        "merchant_upper": name.upper(),
        "merchant_typo": make_typo(name, rng),
        "merchant_mixed_case": make_mixed_case(name, rng),
        "merchant_abbreviation": make_abbreviation(name),
        "alias": alias,
        "alias_lower": alias.lower(),
        "alias_upper": alias.upper(),
        "activity": activity,
        "activity_lower": activity.lower(),
        "activity_upper": activity.upper(),
        "activity_title": activity.title(),
        "activity_typo": make_typo(activity, rng),
        "activity_abbreviation": make_abbreviation(activity),
        "amount_rupees": amount_rupees,
        "payment_method": payment_method,
        "reference": reference,
        "short_reference": short_reference,
        "time": time,
        "time_of_day": time_of_day,
        "location": rng.choice(locations),
        "destination": rng.choice(destinations),
        "city": rng.choice(cities),
        "date_short": (spent_on.strftime("%d-%m-%y") if spent_on else "11-11-26"),
        "emoji": emoji,
        "note": rng.choice(notes),
        "bank_name": rng.choice(bank_names),
    }

    return style.template.format_map(values)


def generate_regular_expenses(
    user: UserRecord,
    persona: PersonaConfig,
    catalog: CatalogConfig,
    categories: list[CategoryRecord],
    rng: random.Random,
    monthly_budgets: dict[str, int],
    recurring_expenses: list[ExpenseRecord],
    date_range: DateRange = (START_DATE, END_DATE),
) -> list[ExpenseRecord]:
    start_date, end_date = date_range

    category_ids = {
        category["name"]: category["id"]
        for category in categories
        if category["user_id"] == user["id"]
    }

    selected_merchants = select_user_merchants(
        persona,
        catalog,
        rng,
    )

    # Calculate recurring totals once per month.
    recurring_totals: defaultdict[str, int] = defaultdict(int)

    for expense in recurring_expenses:
        month = expense["spent_on"].strftime("%Y-%m")
        recurring_totals[month] += expense["amount_minor"]

    expenses: list[ExpenseRecord] = []

    for current_date in iter_dates(start_date, end_date):
        month = current_date.strftime("%Y-%m")

        if month not in monthly_budgets:
            continue

        if month in persona.empty_months:
            continue

        daily_count = sample_daily_count(
            persona,
            current_date,
            rng,
        )

        for _ in range(daily_count):
            category_name = choose_category(persona, rng)

            if category_name not in category_ids:
                raise ValueError(
                    f"User {user['id']} does not have category '{category_name}'"
                )

            merchant = choose_merchant(
                category_name,
                selected_merchants,
                rng,
            )

            amount_rupees = sample_amount(merchant, rng)

            payment_method = rng.choice(merchant.payment_methods)

            description = render_description(
                merchant,
                rng.choice(catalog.description_styles),
                rng,
                amount_rupees,
                payment_method,
                current_date,
            )

            expenses.append(
                {
                    "user_id": user["id"],
                    "amount_minor": amount_rupees * 100,
                    "description": description,
                    "merchant": merchant.name,
                    "category_id": category_ids[category_name],
                    "spent_on": current_date,
                    "payment_method": payment_method,
                }
            )

    # Group regular expenses by month.
    monthly_expenses: defaultdict[str, list[ExpenseRecord]] = defaultdict(list)

    for expense in expenses:
        month = expense["spent_on"].strftime("%Y-%m")
        monthly_expenses[month].append(expense)

    # Scale regular expenses to the remaining monthly budget.
    for month, month_expenses in monthly_expenses.items():
        total = sum(expense["amount_minor"] for expense in month_expenses)

        recurring_total = recurring_totals[month]

        target = max(
            0,
            monthly_budgets[month] * 100 - recurring_total,
        )

        if total == 0:
            continue

        # No budget remains after recurring expenses.
        if target == 0:
            expenses = [
                expense
                for expense in expenses
                if expense["spent_on"].strftime("%Y-%m") != month
            ]
            continue

        # Every expense must have a positive amount.
        if target < len(month_expenses):
            raise ValueError(
                f"Remaining budget for {month} is too small "
                f"to allocate across {len(month_expenses)} expenses"
            )

        for expense in month_expenses:
            expense["amount_minor"] = max(
                1,
                expense["amount_minor"] * target // total,
            )

        # Correct rounding differences without making amounts negative.
        allocated = sum(expense["amount_minor"] for expense in month_expenses)

        difference = target - allocated

        month_expenses[-1]["amount_minor"] += difference

    return expenses


def sample_monthly_budget(
    persona: PersonaConfig,
    rng: random.Random,
) -> int:
    spend = persona.monthly_spend

    return round(
        rng.triangular(
            spend.min_rupees,
            spend.max_rupees,
            spend.median_rupees,
        )
    )


def generate_monthly_budgets(
    persona: PersonaConfig,
    rng: random.Random,
    start_date: date = START_DATE,
    end_date: date = END_DATE,
) -> dict[str, int]:
    budgets: dict[str, int] = {}

    for current_date in iter_dates(start_date, end_date):
        month = current_date.strftime("%Y-%m")

        if month not in budgets and month not in persona.empty_months:
            budgets[month] = sample_monthly_budget(
                persona,
                rng,
            )

    return budgets


def generate_recurring(
    user: UserRecord,
    persona: PersonaConfig,
    catalog: CatalogConfig,
    categories: list[CategoryRecord],
    rng: random.Random,
    date_range: DateRange = (START_DATE, END_DATE),
) -> tuple[list[ExpenseRecord], list[RecurringTruthRecord]]:
    start_date, end_date = date_range

    category_ids = {
        category["name"]: category["id"]
        for category in categories
        if category["user_id"] == user["id"]
    }

    merchant_configs = {
        (category.name, merchant.name): merchant
        for category in catalog.categories
        for merchant in category.merchants
    }

    expenses: list[ExpenseRecord] = []
    ground_truth: list[RecurringTruthRecord] = []

    current_month = date(
        start_date.year,
        start_date.month,
        1,
    )

    while current_month <= end_date:
        month = current_month.strftime("%Y-%m")

        if month not in persona.empty_months:
            for item in persona.recurring_items:
                merchant_config = merchant_configs.get((item.category, item.merchant))

                if merchant_config is None:
                    raise ValueError(
                        f"Recurring merchant '{item.merchant}' "
                        f"not found in category '{item.category}'"
                    )

                if item.category not in category_ids:
                    raise ValueError(
                        f"User {user['id']} does not have category '{item.category}'"
                    )

                jitter = rng.choice([-1, 0, 1])

                last_day = calendar.monthrange(
                    current_month.year,
                    current_month.month,
                )[1]

                day = max(
                    1,
                    min(item.day_of_month + jitter, last_day),
                )

                spent_on = date(
                    current_month.year,
                    current_month.month,
                    day,
                )

                if not start_date <= spent_on <= end_date:
                    continue

                payment_method = rng.choice(merchant_config.payment_methods)

                description = render_description(
                    merchant_config,
                    rng.choice(catalog.description_styles),
                    rng,
                    item.amount_rupees,
                    payment_method,
                    spent_on,
                )

                expense: ExpenseRecord = {
                    "user_id": user["id"],
                    "amount_minor": item.amount_rupees * 100,
                    "description": description,
                    "merchant": item.merchant,
                    "category_id": category_ids[item.category],
                    "spent_on": spent_on,
                    "payment_method": payment_method,
                }

                expenses.append(expense)

                ground_truth.append(
                    {
                        "user_id": user["id"],
                        "merchant": item.merchant,
                        "category": item.category,
                        "amount_minor": item.amount_rupees * 100,
                        "month": month,
                        "spent_on": spent_on,
                    }
                )

        # Move to the next month.
        if current_month.month == 12:
            current_month = date(
                current_month.year + 1,
                1,
                1,
            )
        else:
            current_month = date(
                current_month.year,
                current_month.month + 1,
                1,
            )

    return expenses, ground_truth


def assign_expense_ids(
    expenses: list[ExpenseRecord],
    seed: int,
) -> list[ExpenseRecord]:
    """Assign deterministic, unique UUID5 IDs to generated expenses."""
    namespace = uuid.NAMESPACE_URL

    for index, expense in enumerate(expenses):
        spent_on = expense["spent_on"].isoformat()

        identity = (
            f"spendwise:{seed}:expense:"
            f"{expense['user_id']}:{index}:{spent_on}:"
            f"{expense['amount_minor']}:{expense.get('merchant') or ''}:"
            f"{expense['description']}"
        )

        expense["id"] = str(uuid.uuid5(namespace, identity))

    return expenses


def validate_dataset(dataset: Dataset) -> None:
    """Validate dataset relationships and basic transaction invariants."""
    users = dataset["users"]
    categories = dataset["categories"]
    expenses = dataset["expenses"]

    user_ids = {user["id"] for user in users}
    category_ids = {category["id"] for category in categories}
    expense_ids = [expense["id"] for expense in expenses]

    if len(user_ids) != len(users):
        raise ValueError("Duplicate user IDs found")

    if len(category_ids) != len(categories):
        raise ValueError("Duplicate category IDs found")

    if len(expense_ids) != len(set(expense_ids)):
        raise ValueError("Duplicate expense IDs found")

    for category in categories:
        if category["user_id"] not in user_ids:
            raise ValueError("Category references an unknown user")

    for expense in expenses:
        if expense["user_id"] not in user_ids:
            raise ValueError("Expense references an unknown user")

        category_id = expense["category_id"]
        if category_id is not None and category_id not in category_ids:
            raise ValueError("Expense references an unknown category")

        if expense["amount_minor"] <= 0:
            raise ValueError("Expense amount must be positive")

        if not expense.get("description"):
            raise ValueError("Expense description must not be empty")


def build_dataset(
    seed: int = 1337,
    catalog: CatalogConfig | None = None,
    personas: PersonasConfig | None = None,
    start_date: date = START_DATE,
    end_date: date = END_DATE,
) -> Dataset:
    """
    Build the complete deterministic base dataset.

    Trap injection and snapshot serialization are separate stages.
    """
    if start_date > end_date:
        raise ValueError("start_date must not be after end_date")

    catalog = catalog or load_catalog()
    personas = personas or load_personas()

    users, categories = generate_users(personas, seed)

    all_expenses: list[ExpenseRecord] = []
    all_recurring_truth: list[RecurringTruthRecord] = []
    monthly_budgets: dict[str, dict[str, int]] = {}

    date_range = (start_date, end_date)

    # generate_users preserves persona order, so zip is deterministic.
    for user, persona in zip(users, personas.personas, strict=True):
        budget_rng = make_rng(seed, f"{persona.id}:budgets")
        recurring_rng = make_rng(seed, f"{persona.id}:recurring")
        regular_rng = make_rng(seed, f"{persona.id}:regular")

        budgets = generate_monthly_budgets(
            persona,
            budget_rng,
            start_date,
            end_date,
        )

        recurring_expenses, recurring_truth = generate_recurring(
            user,
            persona,
            catalog,
            categories,
            recurring_rng,
            date_range,
        )

        regular_expenses = generate_regular_expenses(
            user,
            persona,
            catalog,
            categories,
            regular_rng,
            budgets,
            recurring_expenses,
            date_range,
        )

        all_expenses.extend(recurring_expenses)
        all_expenses.extend(regular_expenses)
        all_recurring_truth.extend(recurring_truth)

        monthly_budgets[user["id"]] = budgets

    assign_expense_ids(all_expenses, seed)

    # Stable ordering makes snapshots and hashes reproducible.
    all_expenses.sort(
        key=lambda expense: (
            expense["user_id"],
            expense["spent_on"],
            expense["id"],
        )
    )

    all_recurring_truth.sort(
        key=lambda item: (
            item["user_id"],
            item["spent_on"],
            item["merchant"],
        )
    )

    dataset: Dataset = {
        "seed": seed,
        "start_date": start_date,
        "end_date": end_date,
        "users": users,
        "categories": categories,
        "expenses": all_expenses,
        "recurring_truth": all_recurring_truth,
        "monthly_budgets": monthly_budgets,
    }

    validate_dataset(dataset)

    return dataset
