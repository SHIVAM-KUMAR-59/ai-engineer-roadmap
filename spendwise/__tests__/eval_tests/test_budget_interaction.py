from collections import defaultdict

from eval.data.generator import (
    generate_monthly_budgets,
    generate_recurring,
    generate_regular_expenses,
    generate_users,
    load_catalog,
    load_personas,
    make_rng,
)


def test_combined_monthly_spending_stays_within_budget():
    catalog = load_catalog()
    personas = load_personas()
    users, categories = generate_users(personas, 1337)

    for user, persona in zip(users, personas.personas, strict=True):
        budgets = generate_monthly_budgets(
            persona, make_rng(1337, f"budget:{persona.id}")
        )

        recurring, _ = generate_recurring(
            user,
            persona,
            catalog,
            categories,
            make_rng(1337, f"recurring:{persona.id}"),
        )

        regular = generate_regular_expenses(
            user,
            persona,
            catalog,
            categories,
            make_rng(1337, persona.id),
            budgets,
            recurring,
        )

        totals = defaultdict(int)

        for expense in regular + recurring:
            month = expense["spent_on"].strftime("%Y-%m")
            totals[month] += expense["amount_minor"]

        for month, total in totals.items():
            assert total <= budgets[month] * 100
