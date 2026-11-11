from eval.data.generator import (
    build_dataset,
    validate_dataset,
)


def test_build_dataset_is_deterministic():
    first = build_dataset(seed=1337)
    second = build_dataset(seed=1337)

    assert first == second


def test_different_seeds_produce_different_datasets():
    first = build_dataset(seed=1337)
    second = build_dataset(seed=2026)

    assert first["users"] != second["users"]
    assert first["expenses"] != second["expenses"]


def test_dataset_has_unique_expense_ids():
    dataset = build_dataset(seed=1337)

    ids = [expense["id"] for expense in dataset["expenses"]]

    assert len(ids) == len(set(ids))


def test_dataset_relationships_are_valid():
    dataset = build_dataset(seed=1337)

    validate_dataset(dataset)


def test_dataset_contains_all_three_personas():
    dataset = build_dataset(seed=1337)

    assert len(dataset["users"]) == 3


def test_expense_dates_stay_within_requested_range():
    from datetime import date

    start = date(2026, 5, 1)
    end = date(2026, 10, 31)

    dataset = build_dataset(
        seed=1337,
        start_date=start,
        end_date=end,
    )

    assert all(start <= expense["spent_on"] <= end for expense in dataset["expenses"])


def test_empty_month_has_no_freelancer_expenses():
    dataset = build_dataset(seed=1337)

    freelancer = next(
        user for user in dataset["users"] if user["display_name"] == "Freelancer"
    )

    august_expenses = [
        expense
        for expense in dataset["expenses"]
        if expense["user_id"] == freelancer["id"]
        and expense["spent_on"].strftime("%Y-%m") == "2026-08"
    ]

    assert august_expenses == []
