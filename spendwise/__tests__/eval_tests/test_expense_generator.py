from collections import defaultdict

from eval.data.generator import (
    generate_monthly_budgets,
    generate_regular_expenses,
    generate_users,
    load_catalog,
    load_personas,
    make_rng,
)


def get_budgets(persona):
    return generate_monthly_budgets(
        persona,
        make_rng(1337, f"budget:{persona.id}"),
    )


def test_generates_regular_expenses():
    catalog = load_catalog()
    personas = load_personas()
    users, categories = generate_users(personas, 1337)

    for user, persona in zip(users, personas.personas, strict=True):
        expenses = generate_regular_expenses(
            user,
            persona,
            catalog,
            categories,
            make_rng(1337, persona.id),
            get_budgets(persona),
            [],
        )

        assert len(expenses) > 0
        assert all(expense["amount_minor"] > 0 for expense in expenses)
        assert all(isinstance(expense["amount_minor"], int) for expense in expenses)
        assert all(expense["user_id"] == user["id"] for expense in expenses)

        monthly_totals = defaultdict(int)

        for expense in expenses:
            month = expense["spent_on"].strftime("%Y-%m")
            monthly_totals[month] += expense["amount_minor"]

        budgets = get_budgets(persona)

        for month, total in monthly_totals.items():
            assert total <= budgets[month] * 100


def test_freelancer_empty_month_has_no_regular_expenses():
    catalog = load_catalog()
    personas = load_personas()
    users, categories = generate_users(personas, 1337)

    freelancer = next(p for p in personas.personas if p.id == "freelancer")
    user = next(u for u in users if u["email"] == freelancer.email)

    expenses = generate_regular_expenses(
        user,
        freelancer,
        catalog,
        categories,
        make_rng(1337, freelancer.id),
        get_budgets(freelancer),
        [],
    )

    assert not any(
        expense["spent_on"].strftime("%Y-%m") == "2026-08" for expense in expenses
    )


def test_regular_expenses_exclude_recurring_categories():
    catalog = load_catalog()
    personas = load_personas()
    users, categories = generate_users(personas, 1337)

    for user, persona in zip(users, personas.personas, strict=True):
        expenses = generate_regular_expenses(
            user,
            persona,
            catalog,
            categories,
            make_rng(1337, persona.id),
            get_budgets(persona),
            [],
        )

        category_names = {
            category["id"]: category["name"]
            for category in categories
            if category["user_id"] == user["id"]
        }

        for expense in expenses:
            category_name = category_names[expense["category_id"]]
            assert category_name not in {
                "Rent",
                "Utilities",
                "Subscriptions",
            }
