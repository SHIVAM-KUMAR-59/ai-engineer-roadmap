"""Deterministic answer and evidence scoring helpers."""

from typing import Any


def score_case(actual: dict[str, Any], expected: dict[str, Any]) -> dict[str, bool]:
    """Score status, numeric value, and support-record agreement independently."""
    value = actual.get("answer_value") or {}
    expected_value = expected.get("answer_value") or {}
    return {
        "answer_correct": actual.get("status") == expected.get("status")
        and value.get("amount_minor") == expected_value.get("amount_minor")
        and value.get("count") == expected_value.get("count")
        and value.get("previous_amount_minor")
        == expected_value.get("previous_amount_minor"),
        "numeric_correct": value.get("amount_minor")
        == expected_value.get("amount_minor"),
        "comparison_correct": value.get("previous_amount_minor")
        == expected_value.get("previous_amount_minor"),
        "query_correct": actual.get("operation") == expected.get("operation"),
        "records_correct": actual.get("record_ids") == expected.get("record_ids"),
    }
