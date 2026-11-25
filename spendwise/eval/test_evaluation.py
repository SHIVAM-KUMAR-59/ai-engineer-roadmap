"""Evaluation dataset integrity and scorer behavior tests."""

from datetime import date

from eval.questions import HELDOUT_QUESTIONS, MAIN_QUESTIONS
from eval.runner import _expected, _sql_baseline
from eval.scorer import score_case
from eval.seed import EVALUATION_TODAY, generate_expenses


def test_seed_is_reproducible_and_has_fixed_date_bounds() -> None:
    """All 300 seeded records reproduce exactly within the agreed window."""
    first = generate_expenses()
    assert len(first) == 300
    assert first == generate_expenses()
    assert all(
        date(2026, 5, 1) <= row.expense_date <= EVALUATION_TODAY for row in first
    )
    assert all(isinstance(row.amount_minor, int) for row in first)


def test_main_and_heldout_sets_have_exact_size_and_unique_ids() -> None:
    """Evaluation split sizes and IDs remain stable and disjoint."""
    main_ids = {case["id"] for case in MAIN_QUESTIONS}
    heldout_ids = {case["id"] for case in HELDOUT_QUESTIONS}
    assert len(main_ids) == 30
    assert len(heldout_ids) == 10
    assert not main_ids & heldout_ids


def test_scorer_separates_numeric_and_query_correctness() -> None:
    """A numerically correct answer with the wrong query scores only its value."""
    score = score_case(
        {
            "status": "answered",
            "answer_value": {"amount_minor": 500, "count": 1},
            "operation": "wrong",
            "record_ids": [],
        },
        {
            "status": "answered",
            "answer_value": {"amount_minor": 500, "count": 1},
            "operation": "gold",
            "record_ids": [],
        },
    )
    assert score["numeric_correct"]
    assert not score["query_correct"]


def test_sql_baseline_matches_gold_operations_for_main_set() -> None:
    """Ensure executable SQLite operations reproduce each main gold answer."""
    rows = generate_expenses()
    for case in MAIN_QUESTIONS:
        assert _sql_baseline(case, rows) == _expected(case, rows), case["id"]
