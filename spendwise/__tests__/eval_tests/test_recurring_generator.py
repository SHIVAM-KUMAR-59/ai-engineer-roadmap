from eval.data.generator import (
    generate_recurring,
    generate_users,
    load_catalog,
    load_personas,
    make_rng,
)


def test_generates_recurring_expenses():
    catalog = load_catalog()
    personas = load_personas()
    users, categories = generate_users(personas, 1337)

    for user, persona in zip(users, personas.personas, strict=True):
        expenses, truth = generate_recurring(
            user,
            persona,
            catalog,
            categories,
            make_rng(1337, f"recurring:{persona.id}"),
        )

        expected_months = 5 if persona.empty_months else 6

        assert len(expenses) == len(persona.recurring_items) * expected_months
        assert len(truth) == len(expenses)
        assert all(e["amount_minor"] > 0 for e in expenses)
        assert all(e["user_id"] == user["id"] for e in expenses)


def test_recurring_dates_have_one_day_jitter():
    catalog = load_catalog()
    personas = load_personas()
    users, categories = generate_users(personas, 1337)

    for user, persona in zip(users, personas.personas, strict=True):
        expenses, _ = generate_recurring(
            user,
            persona,
            catalog,
            categories,
            make_rng(1337, f"recurring:{persona.id}"),
        )

        configured_days = {
            (item.merchant, item.day_of_month) for item in persona.recurring_items
        }

        for expense in expenses:
            matching_days = [
                day
                for merchant, day in configured_days
                if merchant == expense["merchant"]
            ]

            assert any(abs(expense["spent_on"].day - day) <= 1 for day in matching_days)


def test_recurring_generation_is_deterministic():
    personas = load_personas()
    catalog = load_catalog()
    users, categories = generate_users(personas, 1337)

    user = users[0]
    persona = personas.personas[0]

    first = generate_recurring(
        user,
        persona,
        catalog,
        categories,
        make_rng(1337, f"recurring:{persona.id}"),
    )
    second = generate_recurring(
        user,
        persona,
        catalog,
        categories,
        make_rng(1337, f"recurring:{persona.id}"),
    )

    assert first == second
