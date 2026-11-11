from eval.data.generator import (
    generate_monthly_budgets,
    load_personas,
    make_rng,
)


def test_monthly_budgets_stay_within_configured_range():
    personas = load_personas()

    for persona in personas.personas:
        budgets = generate_monthly_budgets(
            persona,
            make_rng(1337, f"budget:{persona.id}"),
        )

        for amount in budgets.values():
            assert (
                persona.monthly_spend.min_rupees
                <= amount
                <= persona.monthly_spend.max_rupees
            )


def test_monthly_budgets_are_deterministic():
    persona = load_personas().personas[0]

    first = generate_monthly_budgets(persona, make_rng(1337, f"budget:{persona.id}"))
    second = generate_monthly_budgets(persona, make_rng(1337, f"budget:{persona.id}"))

    assert first == second


def test_empty_months_have_no_budget():
    personas = load_personas()

    freelancer = next(p for p in personas.personas if p.id == "freelancer")

    budgets = generate_monthly_budgets(freelancer, make_rng(1337, "budget:freelancer"))

    assert "2026-08" not in budgets
    assert len(budgets) == 5
