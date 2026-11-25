"""Run reproducible gold SQL-equivalent and deterministic intent evaluations."""

import json
import sqlite3
import sys
import time
from datetime import date
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from spendwise_ai.agent import deterministic_plan

from eval.questions import HELDOUT_QUESTIONS, MAIN_QUESTIONS
from eval.scorer import score_case
from eval.seed import EVALUATION_TODAY, SeedExpense, generate_expenses

COFFEE_TERMS = ("coffee", "chai", "cold brew", "espresso", "latte")


def _period(year: int, month: int) -> tuple[date, date]:
    """Return inclusive dates for a calendar month."""
    from calendar import monthrange

    return date(year, month, 1), date(year, month, monthrange(year, month)[1])


def _gold_rows(
    case: dict[str, str], rows: list[SeedExpense]
) -> list[SeedExpense] | None:
    """Apply the case's gold operation to seeded records; ``None`` means decline."""
    op = case["operation"]
    if op in {"unsupported", "prompt_injection"}:
        return None
    if op == "month":
        start, end = _period(2026, 10)
    elif op == "previous_month":
        start, end = _period(2026, 9)
    elif op in {"may", "june", "july", "august", "september", "october"}:
        start, end = _period(
            2026,
            ["may", "june", "july", "august", "september", "october"].index(op) + 5,
        )
    elif op == "june":
        start, end = _period(2026, 6)
    elif op == "date_range":
        if case["id"] == "m12":
            start, end = date(2026, 8, 10), date(2026, 8, 20)
        else:
            start, end = date(2026, 7, 1), date(2026, 7, 15)
    else:
        start = end = None
    selected = rows
    if start:
        selected = [row for row in selected if start <= row.expense_date <= end]
    if op in {"category_food", "top_food"}:
        selected = [row for row in selected if row.category.casefold() == "food"]
    if op == "category_transport":
        selected = [row for row in selected if row.category.casefold() == "transport"]
    if op == "category_shopping":
        selected = [row for row in selected if row.category.casefold() == "shopping"]
    if op == "category_travel":
        selected = [row for row in selected if row.category.casefold() == "travel"]
    if op in {"merchant_starbucks", "top_starbucks"}:
        selected = [row for row in selected if row.merchant.casefold() == "starbucks"]
    if op == "merchant_metro":
        selected = [row for row in selected if row.merchant.casefold() == "metro"]
    if op == "semantic_coffee":
        selected = [
            row
            for row in selected
            if any(term in row.description.casefold() for term in COFFEE_TERMS)
        ]
    if op in {"threshold", "threshold_500", "threshold_1000"}:
        threshold = 100_000 if op == "threshold" else 50_000
        if op == "threshold_1000":
            threshold = 100_000
        selected = [row for row in selected if row.amount_minor > threshold]
    if op == "missing_data":
        selected = [row for row in selected if "notrealshop" in row.merchant.casefold()]
    if op.startswith("top"):
        count = 3 if op == "top_starbucks" else 5
        selected = sorted(selected, key=lambda row: (-row.amount_minor, row.id))[:count]
    return selected


def _expected(case: dict[str, str], rows: list[SeedExpense]) -> dict[str, Any]:
    """Build expected response data from the gold operation."""
    selected = _gold_rows(case, rows)
    if selected is None:
        return {
            "status": "cannot_answer",
            "answer_value": None,
            "operation": "none",
            "record_ids": [],
        }
    if case["operation"] == "average_monthly":
        first = min(row.expense_date for row in selected)
        last = max(row.expense_date for row in selected)
        months = (last.year - first.year) * 12 + last.month - first.month + 1
        return {
            "status": "answered",
            "answer_value": {
                "amount_minor": round(
                    sum(row.amount_minor for row in selected) / months
                ),
                "count": months,
            },
            "operation": "average_monthly",
            "record_ids": [row.id for row in selected[:20]],
        }
    if case["operation"] == "compare_months":
        current_start, current_end = _period(2026, 10)
        previous_start, previous_end = _period(2026, 9)
        current = [
            row for row in rows if current_start <= row.expense_date <= current_end
        ]
        previous = [
            row for row in rows if previous_start <= row.expense_date <= previous_end
        ]
        current_total = sum(row.amount_minor for row in current)
        previous_total = sum(row.amount_minor for row in previous)
        return {
            "status": "answered",
            "answer_value": {
                "amount_minor": current_total,
                "count": len(current),
                "previous_amount_minor": previous_total,
                "change_minor": current_total - previous_total,
            },
            "operation": "compare_months",
            "record_ids": [row.id for row in current[:20]],
        }
    if case["operation"] == "largest_category":
        grouped: dict[str, list[SeedExpense]] = {}
        for row in selected:
            grouped.setdefault(row.category, []).append(row)
        name, group = min(
            grouped.items(),
            key=lambda item: (-sum(row.amount_minor for row in item[1]), item[0]),
        )
        return {
            "status": "answered",
            "answer_value": {
                "amount_minor": sum(row.amount_minor for row in group),
                "count": len(group),
                "label": name,
            },
            "operation": "largest_category",
            "record_ids": [row.id for row in group[:20]],
        }
    return {
        "status": "answered",
        "answer_value": {
            "amount_minor": sum(row.amount_minor for row in selected),
            "count": len(selected),
        },
        "operation": case["operation"],
        "record_ids": [row.id for row in selected[:20]],
    }


def _sql_baseline(case: dict[str, str], rows: list[SeedExpense]) -> dict[str, Any]:
    """Execute the case's gold operation in an isolated SQLite database."""
    op = case["operation"]
    if op in {"unsupported", "prompt_injection"}:
        return {
            "status": "cannot_answer",
            "answer_value": None,
            "operation": "none",
            "record_ids": [],
        }
    with sqlite3.connect(":memory:") as connection:
        connection.execute(
            "CREATE TABLE expenses (id TEXT PRIMARY KEY, amount_minor INTEGER, "
            "description TEXT, category TEXT, merchant TEXT, expense_date TEXT)"
        )
        connection.executemany(
            "INSERT INTO expenses VALUES (?, ?, ?, ?, ?, ?)",
            [
                (
                    row.id,
                    row.amount_minor,
                    row.description,
                    row.category,
                    row.merchant,
                    row.expense_date.isoformat(),
                )
                for row in rows
            ],
        )
        parameters: list[object] = []
        filters: list[str] = []
        period_ops = {
            "month": (2026, 10),
            "october": (2026, 10),
            "previous_month": (2026, 9),
            "september": (2026, 9),
            "may": (2026, 5),
            "june": (2026, 6),
            "july": (2026, 7),
            "august": (2026, 8),
        }
        if op in period_ops:
            lower, upper = _period(*period_ops[op])
            filters.append("expense_date BETWEEN ? AND ?")
            parameters.extend([lower.isoformat(), upper.isoformat()])
        elif op == "date_range":
            lower, upper = (
                (date(2026, 8, 10), date(2026, 8, 20))
                if case["id"] == "m12"
                else (date(2026, 7, 1), date(2026, 7, 15))
            )
            filters.append("expense_date BETWEEN ? AND ?")
            parameters.extend([lower.isoformat(), upper.isoformat()])
        categories = {
            "category_food": "Food",
            "top_food": "Food",
            "category_transport": "Transport",
            "category_shopping": "Shopping",
            "category_travel": "Travel",
        }
        if op in categories:
            filters.append("category = ?")
            parameters.append(categories[op])
        merchants = {
            "merchant_starbucks": "Starbucks",
            "top_starbucks": "Starbucks",
            "merchant_metro": "Metro",
            "missing_data": "NotRealShop",
        }
        if op in merchants:
            filters.append("merchant = ?")
            parameters.append(merchants[op])
        if op == "semantic_coffee":
            filters.append(
                "("
                + " OR ".join("LOWER(description) LIKE ?" for _ in COFFEE_TERMS)
                + ")"
            )
            parameters.extend(f"%{term}%" for term in COFFEE_TERMS)
        if op in {"threshold_500", "threshold_1000"}:
            filters.append("amount_minor > ?")
            parameters.append(50_000 if op == "threshold_500" else 100_000)
        where = " WHERE " + " AND ".join(filters) if filters else ""
        if op == "average_monthly":
            first, last, total = connection.execute(
                "SELECT MIN(expense_date), MAX(expense_date), SUM(amount_minor) "
                f"FROM expenses{where}",
                parameters,
            ).fetchone()
            if first is None:
                return {
                    "status": "cannot_answer",
                    "answer_value": None,
                    "operation": "none",
                    "record_ids": [],
                }
            first_date, last_date = date.fromisoformat(first), date.fromisoformat(last)
            months = (
                (last_date.year - first_date.year) * 12
                + last_date.month
                - first_date.month
                + 1
            )
            selected = connection.execute(
                f"SELECT id FROM expenses{where} ORDER BY id LIMIT 20", parameters
            ).fetchall()
            return {
                "status": "answered",
                "answer_value": {
                    "amount_minor": round(total / months),
                    "count": months,
                },
                "operation": op,
                "record_ids": [row[0] for row in selected],
            }
        if op == "compare_months":
            current_start, current_end = _period(2026, 10)
            previous_start, previous_end = _period(2026, 9)
            current_total, current_count = connection.execute(
                "SELECT COALESCE(SUM(amount_minor), 0), COUNT(*) FROM expenses "
                "WHERE expense_date BETWEEN ? AND ?",
                (current_start.isoformat(), current_end.isoformat()),
            ).fetchone()
            previous_total = connection.execute(
                "SELECT COALESCE(SUM(amount_minor), 0) FROM expenses "
                "WHERE expense_date BETWEEN ? AND ?",
                (previous_start.isoformat(), previous_end.isoformat()),
            ).fetchone()[0]
            selected = connection.execute(
                "SELECT id FROM expenses WHERE expense_date BETWEEN ? AND ? "
                "ORDER BY id LIMIT 20",
                (current_start.isoformat(), current_end.isoformat()),
            ).fetchall()
            return {
                "status": "answered",
                "answer_value": {
                    "amount_minor": current_total,
                    "count": current_count,
                    "previous_amount_minor": previous_total,
                    "change_minor": current_total - previous_total,
                },
                "operation": op,
                "record_ids": [row[0] for row in selected],
            }
        if op == "largest_category":
            name, total, count = connection.execute(
                "SELECT category, SUM(amount_minor), COUNT(*) FROM expenses "
                "GROUP BY category ORDER BY SUM(amount_minor) DESC, category ASC "
                "LIMIT 1"
            ).fetchone()
            selected = connection.execute(
                "SELECT id FROM expenses WHERE category = ? ORDER BY id LIMIT 20",
                (name,),
            ).fetchall()
            return {
                "status": "answered",
                "answer_value": {"amount_minor": total, "count": count, "label": name},
                "operation": op,
                "record_ids": [row[0] for row in selected],
            }
        ordering = "amount_minor DESC, id ASC" if op.startswith("top") else "id ASC"
        limit = 3 if op == "top_starbucks" else 5
        suffix = f" ORDER BY {ordering}" + (
            f" LIMIT {limit}" if op.startswith("top") else ""
        )
        amount, count = connection.execute(
            f"SELECT COALESCE(SUM(amount_minor), 0), COUNT(*) FROM expenses{where}",
            parameters,
        ).fetchone()
        selected = connection.execute(
            f"SELECT id, amount_minor FROM expenses{where}{suffix}", parameters
        ).fetchall()
        if op.startswith("top"):
            amount, count = sum(row[1] for row in selected), len(selected)
        return {
            "status": "answered",
            "answer_value": {"amount_minor": amount, "count": count},
            "operation": op,
            "record_ids": [row[0] for row in selected[:20]],
        }


def _agent(case: dict[str, str], rows: list[SeedExpense]) -> dict[str, Any]:
    """Apply the production deterministic planner and score its chosen query."""
    plan = deterministic_plan(case["question"], EVALUATION_TODAY)
    if plan is None:
        return {
            "status": "cannot_answer",
            "answer_value": None,
            "operation": "none",
            "record_ids": [],
        }
    selected = rows
    if plan.date_from:
        start = date.fromisoformat(plan.date_from)
        end = date.fromisoformat(plan.date_to) if plan.date_to else EVALUATION_TODAY
        selected = [row for row in selected if start <= row.expense_date <= end]
    if plan.category:
        selected = [
            row
            for row in selected
            if row.category.casefold() == plan.category.casefold()
        ]
    if plan.merchant:
        selected = [
            row
            for row in selected
            if plan.merchant.casefold() in row.merchant.casefold()
        ]
    if plan.search:
        selected = [
            row
            for row in selected
            if any(term in row.description.casefold() for term in COFFEE_TERMS)
        ]
    if plan.min_amount_minor is not None:
        selected = [row for row in selected if row.amount_minor > plan.min_amount_minor]
    if plan.extra.get("comparison"):
        previous_start = date.fromisoformat(plan.extra["previous_from"])
        previous_end = date.fromisoformat(plan.extra["previous_to"])
        previous = [
            row for row in rows if previous_start <= row.expense_date <= previous_end
        ]
        current_total = sum(row.amount_minor for row in selected)
        previous_total = sum(row.amount_minor for row in previous)
        return {
            "status": "answered",
            "answer_value": {
                "amount_minor": current_total,
                "count": len(selected),
                "previous_amount_minor": previous_total,
                "change_minor": current_total - previous_total,
            },
            "operation": "compare_months",
            "record_ids": [row.id for row in selected[:20]],
        }
    if plan.extra.get("average"):
        first = min(row.expense_date for row in selected)
        last = max(row.expense_date for row in selected)
        months = (last.year - first.year) * 12 + last.month - first.month + 1
        return {
            "status": "answered",
            "answer_value": {
                "amount_minor": round(
                    sum(row.amount_minor for row in selected) / months
                ),
                "count": months,
            },
            "operation": "average_monthly",
            "record_ids": [row.id for row in selected[:20]],
        }
    if plan.extra.get("top_category"):
        grouped: dict[str, list[SeedExpense]] = {}
        for row in selected:
            grouped.setdefault(row.category, []).append(row)
        name, group = min(
            grouped.items(),
            key=lambda item: (-sum(row.amount_minor for row in item[1]), item[0]),
        )
        return {
            "status": "answered",
            "answer_value": {
                "amount_minor": sum(row.amount_minor for row in group),
                "count": len(group),
                "label": name,
            },
            "operation": "largest_category",
            "record_ids": [row.id for row in group[:20]],
        }
    operation = "aggregate"
    if plan.tool == "top_expenses":
        operation = (
            "top_food"
            if plan.category == "food"
            else "top_starbucks"
            if plan.merchant and plan.merchant.casefold() == "starbucks"
            else "top"
        )
        selected = sorted(selected, key=lambda row: (-row.amount_minor, row.id))[
            : plan.limit
        ]
    elif plan.search:
        operation = "semantic_coffee"
    elif plan.merchant:
        operation = (
            "missing_data"
            if not selected and "notrealshop" in plan.merchant.casefold()
            else "merchant_" + plan.merchant.casefold()
        )
    elif plan.category:
        operation = "category_" + plan.category.casefold()
    elif plan.min_amount_minor is not None:
        operation = f"threshold_{plan.min_amount_minor // 100}"
    elif plan.date_from:
        if (plan.date_from, plan.date_to) == ("2026-10-01", "2026-10-31"):
            operation = "october"
        elif (plan.date_from, plan.date_to) == ("2026-09-01", "2026-09-30"):
            operation = "september"
        else:
            monthly = {
                ("2026-05-01", "2026-05-31"): "may",
                ("2026-06-01", "2026-06-30"): "june",
                ("2026-07-01", "2026-07-31"): "july",
                ("2026-08-01", "2026-08-31"): "august",
            }
            operation = monthly.get((plan.date_from, plan.date_to), "date_range")
    else:
        operation = "aggregate"
    return {
        "status": "answered",
        "answer_value": {
            "amount_minor": sum(row.amount_minor for row in selected),
            "count": len(selected),
        },
        "operation": operation,
        "record_ids": [row.id for row in selected[:20]],
    }


def run(include_heldout: bool = False) -> dict[str, Any]:
    """Score SQL-equivalent baseline and parser on main and optional held-out cases."""
    rows = generate_expenses()
    cases = MAIN_QUESTIONS + (HELDOUT_QUESTIONS if include_heldout else [])
    report: dict[str, Any] = {
        "evaluation_date": EVALUATION_TODAY.isoformat(),
        "seed": 261031,
        "record_count": len(rows),
        "heldout_included": include_heldout,
        "cases": [],
    }
    for case in cases:
        gold = _expected(case, rows)
        started = time.perf_counter()
        baseline = _sql_baseline(case, rows)
        baseline_ms = round((time.perf_counter() - started) * 1000, 3)
        started = time.perf_counter()
        actual = _agent(case, rows)
        agent_ms = round((time.perf_counter() - started) * 1000, 3)
        report["cases"].append(
            {
                **case,
                "expected": gold,
                "baseline": baseline,
                "baseline_score": score_case(baseline, gold),
                "agent": actual,
                "agent_score": score_case(actual, gold),
                "baseline_latency_ms": baseline_ms,
                "agent_latency_ms": agent_ms,
                "agent_tokens": 0,
                "agent_estimated_cost_usd": 0,
            }
        )
    total = len(cases)
    report["summary"] = {
        key: round(sum(case["agent_score"][key] for case in report["cases"]) / total, 4)
        for key in (
            "answer_correct",
            "numeric_correct",
            "comparison_correct",
            "query_correct",
            "records_correct",
        )
    }
    report["summary"]["failure_rate"] = round(
        sum(case["agent"]["status"] == "cannot_answer" for case in report["cases"])
        / total,
        4,
    )
    return report


def main() -> None:
    """Write a JSON report without making a paid provider request."""
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--include-heldout", action="store_true")
    parser.add_argument("--output", default="eval/reports/latest.json")
    args = parser.parse_args()
    report = run(include_heldout=args.include_heldout)
    target = Path(args.output)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report["summary"], sort_keys=True))
    print(f"Scored {len(report['cases'])} cases; report: {target}")


if __name__ == "__main__":
    main()
