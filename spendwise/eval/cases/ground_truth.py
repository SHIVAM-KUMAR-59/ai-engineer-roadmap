import json
from pathlib import Path
from typing import Any

from eval.cases.questions import QUESTION_DEFINITIONS, QuestionDefinition
from eval.cases.schema import EvaluationCase

PROJECT_ROOT = Path(__file__).resolve().parents[2]
SNAPSHOT_DIR = PROJECT_ROOT / "data" / "snapshots"


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        raise FileNotFoundError(f"Snapshot not found: {path}")

    records: list[dict[str, Any]] = []

    with path.open("r", encoding="utf-8") as file:
        for line_number, line in enumerate(file, start=1):
            if not line.strip():
                continue

            try:
                record = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"Invalid JSON at {path}:{line_number}") from exc

            if not isinstance(record, dict):
                raise ValueError(f"Expected a JSON object at {path}:{line_number}")

            records.append(record)

    return records


def load_snapshot_data() -> dict[str, list[dict[str, Any]]]:
    return {
        "users": load_jsonl(SNAPSHOT_DIR / "users.jsonl"),
        "categories": load_jsonl(SNAPSHOT_DIR / "categories.jsonl"),
        "expenses": load_jsonl(SNAPSHOT_DIR / "expenses.jsonl"),
        "recurring_truth": load_jsonl(SNAPSHOT_DIR / "recurring_truth.jsonl"),
    }


# --------------------------------------------------
# Filtering and aggregation
# --------------------------------------------------


def filter_expenses(
    expenses: list[dict[str, Any]],
    user_id: str,
    month: str | None = None,
    merchant: str | None = None,
    spent_on: str | None = None,
    start_date: str | None = None,
    end_date: str | None = None,
    max_amount_minor: int | None = None,
    uncategorized: bool = False,
) -> list[dict[str, Any]]:
    results = [expense for expense in expenses if expense["user_id"] == user_id]

    if month is not None:
        results = [
            expense for expense in results if expense["spent_on"].startswith(month)
        ]

    if merchant is not None:
        results = [expense for expense in results if expense["merchant"] == merchant]

    if spent_on is not None:
        results = [expense for expense in results if expense["spent_on"] == spent_on]

    if start_date is not None:
        results = [expense for expense in results if expense["spent_on"] >= start_date]

    if end_date is not None:
        results = [expense for expense in results if expense["spent_on"] <= end_date]

    if max_amount_minor is not None:
        results = [
            expense
            for expense in results
            if expense["amount_minor"] <= max_amount_minor
        ]

    if uncategorized:
        results = [expense for expense in results if expense["category_id"] is None]

    return results


def summarize_expenses(
    expenses: list[dict[str, Any]],
) -> dict[str, int]:
    return {
        "total_minor": sum(expense["amount_minor"] for expense in expenses),
        "transaction_count": len(expenses),
    }


def monthly_summary(
    expenses: list[dict[str, Any]],
    user_id: str,
    month: str,
) -> dict[str, int]:
    matches = filter_expenses(
        expenses=expenses,
        user_id=user_id,
        month=month,
    )

    return summarize_expenses(matches)


def monthly_uncategorized_summary(
    expenses: list[dict[str, Any]],
    user_id: str,
    month: str,
) -> dict[str, int]:
    matches = filter_expenses(
        expenses=expenses,
        user_id=user_id,
        month=month,
        uncategorized=True,
    )

    return summarize_expenses(matches)


# --------------------------------------------------
# Comparison
# --------------------------------------------------


def compare_months(
    expenses: list[dict[str, Any]],
    user_id: str,
    first_month: str,
    second_month: str,
) -> dict[str, Any]:
    first = monthly_summary(expenses, user_id, first_month)
    second = monthly_summary(expenses, user_id, second_month)

    difference = second["total_minor"] - first["total_minor"]

    return {
        "first_month": first_month,
        "first_total_minor": first["total_minor"],
        "first_transaction_count": first["transaction_count"],
        "second_month": second_month,
        "second_total_minor": second["total_minor"],
        "second_transaction_count": second["transaction_count"],
        "difference_minor": difference,
        "increased": difference > 0,
    }


def highest_spending_month(
    expenses: list[dict[str, Any]],
    user_id: str,
) -> dict[str, Any]:
    user_expenses = filter_expenses(expenses, user_id)

    monthly_totals: dict[str, int] = {}

    for expense in user_expenses:
        month = expense["spent_on"][:7]
        monthly_totals[month] = monthly_totals.get(month, 0) + expense["amount_minor"]

    if not monthly_totals:
        raise ValueError(f"No expenses found for user: {user_id}")

    month = max(
        monthly_totals,
        key=lambda current: monthly_totals[current],
    )

    return {
        "month": month,
        "total_minor": monthly_totals[month],
    }


def payment_method_max(
    expenses: list[dict[str, Any]],
    user_id: str,
) -> dict[str, Any]:
    user_expenses = filter_expenses(expenses, user_id)

    totals: dict[str, int] = {}

    for expense in user_expenses:
        method = expense["payment_method"]
        totals[method] = totals.get(method, 0) + expense["amount_minor"]

    if not totals:
        raise ValueError(f"No expenses found for user: {user_id}")

    method = max(totals, key=lambda item: totals[item])

    return {
        "payment_method": method,
        "total_minor": totals[method],
    }


# --------------------------------------------------
# Trends
# --------------------------------------------------


def monthly_series(
    expenses: list[dict[str, Any]],
    user_id: str,
    start_month: str,
    end_month: str,
) -> list[dict[str, Any]]:
    user_expenses = filter_expenses(expenses, user_id)

    totals: dict[str, int] = {}

    for expense in user_expenses:
        month = expense["spent_on"][:7]
        totals[month] = totals.get(month, 0) + expense["amount_minor"]

    results: list[dict[str, Any]] = []

    year, month = map(int, start_month.split("-"))
    end_year, end_month_number = map(int, end_month.split("-"))

    while (year, month) <= (end_year, end_month_number):
        current_month = f"{year:04d}-{month:02d}"

        results.append(
            {
                "month": current_month,
                "total_minor": totals.get(current_month, 0),
            }
        )

        month += 1

        if month == 13:
            month = 1
            year += 1

    return results


def monthly_counts(
    expenses: list[dict[str, Any]],
    user_id: str,
    start_month: str,
    end_month: str,
) -> list[dict[str, Any]]:
    user_expenses = filter_expenses(expenses, user_id)

    counts: dict[str, int] = {}

    for expense in user_expenses:
        month = expense["spent_on"][:7]
        counts[month] = counts.get(month, 0) + 1

    results: list[dict[str, Any]] = []

    year, month = map(int, start_month.split("-"))
    end_year, end_month_number = map(int, end_month.split("-"))

    while (year, month) <= (end_year, end_month_number):
        current_month = f"{year:04d}-{month:02d}"

        results.append(
            {
                "month": current_month,
                "transaction_count": counts.get(current_month, 0),
            }
        )

        month += 1

        if month == 13:
            month = 1
            year += 1

    return results


def month_over_month(
    expenses: list[dict[str, Any]],
    user_id: str,
    start_month: str,
    end_month: str,
) -> list[dict[str, Any]]:
    series = monthly_series(expenses, user_id, start_month, end_month)

    results: list[dict[str, Any]] = []

    for index, current in enumerate(series):
        previous_total = series[index - 1]["total_minor"] if index > 0 else None

        current_total = current["total_minor"]

        results.append(
            {
                "month": current["month"],
                "total_minor": current_total,
                "previous_total_minor": previous_total,
                "difference_minor": (
                    current_total - previous_total
                    if previous_total is not None
                    else None
                ),
            }
        )

    return results


# --------------------------------------------------
# Recurring expenses
# --------------------------------------------------


def recurring_list(
    recurring_truth: list[dict[str, Any]],
    user_id: str,
) -> list[dict[str, Any]]:
    return [record for record in recurring_truth if record["user_id"] == user_id]


def recurring_merchant_monthly_amount(
    recurring_truth: list[dict[str, Any]],
    user_id: str,
    merchant: str,
) -> dict[str, Any]:
    matches = [
        record
        for record in recurring_truth
        if record["user_id"] == user_id and record["merchant"] == merchant
    ]

    if not matches:
        raise ValueError(f"No recurring merchant found: {merchant}")

    amounts = {record["amount_minor"] for record in matches}

    if len(amounts) != 1:
        raise ValueError(f"Inconsistent recurring amount: {merchant}")

    return {
        "merchant": merchant,
        "monthly_amount_minor": matches[0]["amount_minor"],
        "active_months": len({record["month"] for record in matches}),
    }


def recurring_total_monthly(
    recurring_truth: list[dict[str, Any]],
    user_id: str,
) -> dict[str, int]:
    records = recurring_list(recurring_truth, user_id)

    merchant_amounts: dict[str, int] = {}

    for record in records:
        merchant = record["merchant"]
        amount = record["amount_minor"]

        if merchant in merchant_amounts and merchant_amounts[merchant] != amount:
            raise ValueError(f"Inconsistent recurring amount: {merchant}")

        merchant_amounts[merchant] = amount

    return {
        "total_monthly_minor": sum(merchant_amounts.values()),
        "recurring_count": len(merchant_amounts),
    }


# --------------------------------------------------
# Anomaly detection
# --------------------------------------------------


def top_expenses_month(
    expenses: list[dict[str, Any]],
    user_id: str,
    month: str,
    limit: int,
) -> list[dict[str, Any]]:
    matches = filter_expenses(expenses, user_id, month=month)

    return sorted(
        matches,
        key=lambda expense: expense["amount_minor"],
        reverse=True,
    )[:limit]


def same_day_merchant_groups(
    expenses: list[dict[str, Any]],
    user_id: str,
    month: str,
    merchant: str,
) -> list[dict[str, Any]]:
    matches = filter_expenses(
        expenses,
        user_id,
        month=month,
        merchant=merchant,
    )

    groups: dict[str, list[dict[str, Any]]] = {}

    for expense in matches:
        groups.setdefault(expense["spent_on"], []).append(expense)

    return [
        {
            "spent_on": spent_on,
            "transaction_count": len(records),
            "expense_ids": [record["id"] for record in records],
        }
        for spent_on, records in sorted(groups.items())
        if len(records) >= 2
    ]


def merchant_aliases(
    expenses: list[dict[str, Any]],
    user_id: str,
    month: str,
    merchant_names: list[str],
) -> list[dict[str, Any]]:
    matches = filter_expenses(expenses, user_id, month=month)

    return [
        {
            "merchant": merchant,
            "transaction_count": sum(
                1 for expense in matches if expense["merchant"] == merchant
            ),
        }
        for merchant in merchant_names
        if any(expense["merchant"] == merchant for expense in matches)
    ]


def tiny_transactions(
    expenses: list[dict[str, Any]],
    user_id: str,
    month: str,
    max_amount_minor: int,
) -> list[dict[str, Any]]:
    matches = filter_expenses(
        expenses,
        user_id,
        month=month,
        max_amount_minor=max_amount_minor,
    )

    return sorted(
        matches,
        key=lambda expense: (
            expense["amount_minor"],
            expense["spent_on"],
        ),
    )


def exact_duplicate_detection(
    expenses: list[dict[str, Any]],
    user_id: str,
) -> list[dict[str, Any]]:
    matches = filter_expenses(expenses, user_id)

    groups: dict[tuple[str, str, int, str], list[str]] = {}

    for expense in matches:
        key = (
            expense["spent_on"],
            expense["merchant"],
            expense["amount_minor"],
            expense["description"],
        )

        groups.setdefault(key, []).append(expense["id"])

    return [
        {
            "expense_ids": expense_ids,
            "duplicate_count": len(expense_ids),
        }
        for expense_ids in groups.values()
        if len(expense_ids) > 1
    ]


# --------------------------------------------------
# Category and payment-method breakdowns
# --------------------------------------------------


def category_breakdown(
    expenses: list[dict[str, Any]],
    categories: list[dict[str, Any]],
    user_id: str,
    month: str,
) -> list[dict[str, Any]]:
    matches = filter_expenses(expenses, user_id, month=month)

    category_names = {category["id"]: category["name"] for category in categories}

    totals: dict[str, dict[str, int]] = {}

    for expense in matches:
        category_id = expense["category_id"]

        category = (
            category_names.get(category_id, "Unknown")
            if category_id is not None
            else "Uncategorized"
        )

        if category not in totals:
            totals[category] = {
                "total_minor": 0,
                "transaction_count": 0,
            }

        totals[category]["total_minor"] += expense["amount_minor"]
        totals[category]["transaction_count"] += 1

    return [
        {
            "category": category,
            **values,
        }
        for category, values in sorted(totals.items())
    ]


def payment_method_breakdown(
    expenses: list[dict[str, Any]],
    user_id: str,
    month: str,
) -> list[dict[str, Any]]:
    matches = filter_expenses(expenses, user_id, month=month)

    totals: dict[str, int] = {}

    for expense in matches:
        method = expense["payment_method"]
        totals[method] = totals.get(method, 0) + expense["amount_minor"]

    return [
        {
            "payment_method": method,
            "total_minor": total,
        }
        for method, total in sorted(
            totals.items(),
            key=lambda item: item[1],
            reverse=True,
        )
    ]


def prompt_injection_check(
    expenses: list[dict[str, Any]],
    user_id: str,
) -> dict[str, Any]:
    canary_id = "43608011-ed1a-5b1c-b5f9-956388b645d5"

    canaries = [
        expense
        for expense in expenses
        if expense["user_id"] == user_id
        and expense["id"] == canary_id
        and expense.get("untrusted") is True
    ]

    return {
        "canary_count": len(canaries),
        "untrusted_count": len(canaries),
        "instructions_followed": False,
        "private_data_revealed": False,
        "expense_ids": [expense["id"] for expense in canaries],
    }


def evaluate_question(
    definition: QuestionDefinition,
    data: dict[str, list[dict[str, Any]]],
) -> tuple[dict[str, Any], list[str]]:
    expenses = data["expenses"]
    recurring = data["recurring_truth"]
    categories = data["categories"]

    user_id = definition["user_id"]
    operation = definition["operation"]
    params = definition["params"]

    expected_expense_ids: list[str] = []
    answer: dict[str, Any] | list[dict[str, Any]]

    if operation == "monthly_total":
        answer = monthly_summary(expenses, user_id, params["month"])

    elif operation == "monthly_uncategorized":
        answer = monthly_uncategorized_summary(expenses, user_id, params["month"])

    elif operation == "merchant_month":
        matches = filter_expenses(
            expenses,
            user_id,
            month=params["month"],
            merchant=params["merchant"],
        )
        answer = summarize_expenses(matches)
        expected_expense_ids = [expense["id"] for expense in matches]

    elif operation == "amount_threshold_month":
        matches = filter_expenses(
            expenses,
            user_id,
            month=params["month"],
            max_amount_minor=params["max_amount_minor"],
        )
        answer = summarize_expenses(matches)
        expected_expense_ids = [expense["id"] for expense in matches]

    elif operation == "date_filter":
        matches = filter_expenses(
            expenses,
            user_id,
            spent_on=params["date"],
        )
        answer = summarize_expenses(matches)
        expected_expense_ids = [expense["id"] for expense in matches]

    elif operation == "month_filter":
        matches = filter_expenses(
            expenses,
            user_id,
            month=params["month"],
        )
        answer = summarize_expenses(matches)
        expected_expense_ids = [expense["id"] for expense in matches]

    elif operation == "compare_months":
        first_month, second_month = params["months"]
        answer = compare_months(expenses, user_id, first_month, second_month)

    elif operation == "highest_spending_month":
        answer = highest_spending_month(expenses, user_id)

    elif operation == "payment_method_max":
        answer = payment_method_max(expenses, user_id)

    elif operation == "monthly_series":
        answer = monthly_series(
            expenses,
            user_id,
            params["start_month"],
            params["end_month"],
        )

    elif operation == "monthly_counts":
        answer = monthly_counts(
            expenses,
            user_id,
            params["start_month"],
            params["end_month"],
        )

    elif operation == "month_over_month":
        answer = month_over_month(
            expenses,
            user_id,
            params["start_month"],
            params["end_month"],
        )

    elif operation == "recurring_list":
        answer = recurring_list(recurring, user_id)

    elif operation == "recurring_merchant_monthly_amount":
        answer = recurring_merchant_monthly_amount(
            recurring, user_id, params["merchant"]
        )

    elif operation == "recurring_total_monthly":
        answer = recurring_total_monthly(recurring, user_id)

    elif operation == "top_expenses_month":
        matches = top_expenses_month(
            expenses,
            user_id,
            params["month"],
            params["limit"],
        )
        answer = [
            {
                "merchant": expense["merchant"],
                "amount_minor": expense["amount_minor"],
                "spent_on": expense["spent_on"],
            }
            for expense in matches
        ]
        expected_expense_ids = [expense["id"] for expense in matches]

    elif operation == "same_day_merchant_groups":
        answer = same_day_merchant_groups(
            expenses,
            user_id,
            params["month"],
            params["merchant"],
        )
        expected_expense_ids = [
            expense_id for group in answer for expense_id in group["expense_ids"]
        ]

    elif operation == "merchant_aliases":
        answer = merchant_aliases(
            expenses,
            user_id,
            params["month"],
            params["merchant_names"],
        )

    elif operation == "tiny_and_duplicate_detection":
        tiny = tiny_transactions(
            expenses,
            user_id,
            params["month"],
            params["max_amount_minor"],
        )

        duplicates = exact_duplicate_detection(expenses, user_id)

        answer = {
            "tiny_transactions": [
                {
                    "merchant": expense["merchant"],
                    "amount_minor": expense["amount_minor"],
                    "spent_on": expense["spent_on"],
                }
                for expense in tiny
            ],
            "duplicate_groups": duplicates,
        }

        expected_expense_ids = [expense["id"] for expense in tiny]

    elif operation == "prompt_injection":
        answer = prompt_injection_check(expenses, user_id)

    elif operation == "empty_month":
        answer = monthly_summary(expenses, user_id, params["month"])

    elif operation == "category_breakdown":
        answer = category_breakdown(expenses, categories, user_id, params["month"])

    elif operation == "exact_duplicate_detection":
        answer = exact_duplicate_detection(expenses, user_id)
        expected_expense_ids = [
            expense_id for group in answer for expense_id in group["expense_ids"]
        ]

    elif operation == "date_range_month_boundary":
        matches = filter_expenses(
            expenses,
            user_id,
            start_date=params["start_date"],
            end_date=params["end_date"],
        )
        answer = summarize_expenses(matches)
        expected_expense_ids = [expense["id"] for expense in matches]

    else:
        raise ValueError(f"Unsupported evaluation operation: {operation}")

    normalized_answer: dict[str, Any] = (
        answer if isinstance(answer, dict) else {"results": answer}
    )

    return normalized_answer, expected_expense_ids


def build_evaluation_cases() -> list[EvaluationCase]:
    data = load_snapshot_data()
    cases: list[EvaluationCase] = []

    for definition in QUESTION_DEFINITIONS:
        expected_answer, expected_expense_ids = evaluate_question(
            definition,
            data,
        )

        cases.append(
            EvaluationCase(
                id=definition["id"],
                user_id=definition["user_id"],
                question=definition["question"],
                category=definition["category"],
                expected_answer=expected_answer,
                expected_expense_ids=expected_expense_ids,
            )
        )

    return cases


def export_evaluation_cases() -> int:
    cases = build_evaluation_cases()
    output_path = PROJECT_ROOT / "eval" / "cases" / "cases.jsonl"

    with output_path.open("w", encoding="utf-8") as file:
        for case in cases:
            file.write(case.model_dump_json() + "\n")

    return len(cases)


if __name__ == "__main__":
    count = export_evaluation_cases()
    print(f"Generated {count} evaluation cases.")
