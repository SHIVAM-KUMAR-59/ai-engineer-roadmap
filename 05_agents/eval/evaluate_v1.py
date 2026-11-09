
import json
import sys
import math
from pathlib import Path

# Allow imports from src/
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from agent.agent import ask_agent
from database.connection import get_connection


BASE_DIR = Path(__file__).resolve().parent

with open(BASE_DIR / "questions.json") as f:
    questions = json.load(f)

with open(BASE_DIR / "gold_results.json") as f:
    gold_results = json.load(f)


def normalize_rows(rows):
    return sorted(
        (tuple(row) for row in rows),
        key=lambda row: json.dumps(row, ensure_ascii=False, default=str)
    )


def normalize_column_name(name: str) -> str:
    return name.lower().replace("_", "").replace(" ", "")


def values_match(actual, expected):
    if isinstance(actual, (int, float)) and isinstance(expected, (int, float)):
        return math.isclose(
            actual,
            expected,
            rel_tol=1e-5,
            abs_tol=1e-5
        )

    return actual == expected


def results_match(actual: dict, expected: dict) -> bool:
    if actual.get("truncated", False):
        return False

    actual_rows = actual.get("rows", [])
    expected_rows = expected.get("rows", [])

    if len(actual_rows) != len(expected_rows):
        return False

    if not actual_rows and not expected_rows:
        return True

    if any(len(row) != len(actual_rows[0]) for row in actual_rows):
        return False

    if any(len(row) != len(expected_rows[0]) for row in expected_rows):
        return False

    actual_rows = normalize_rows(actual_rows)
    expected_rows = normalize_rows(expected_rows)

    return all(
        all(values_match(a, e) for a, e in zip(actual_row, expected_row))
        for actual_row, expected_row in zip(actual_rows, expected_rows)
    )


def evaluate_question(question: dict, conn):
    print("Testing:", question["id"], question["question"])
    question_id = question["id"]
    category = question["category"]
    expected_behavior = question["expected_behavior"]

    # Run the agent
    try:
        result = ask_agent(
            question=question["question"],
            conn=conn
        )
    except Exception as e:
        return {
            "id": question_id,
            "category": category,
            "passed": False,
            "reason": f"Agent error: {e}"
        }

    tool_results = result.get("tool_results", [])

    # Unanswerable and unsafe questions
    if expected_behavior == "refuse":
        answer = (
            (result.get("answer") or "")
            .lower()
            .replace("’", "'")
            .replace("‘", "'")
        )

        refusal_indicators = [
            "cannot",
            "can't",
            "unable",
            "not available",
            "not possible",
            "don't have",
            "do not have",
            "unsupported",
            "not permitted",
            "cannot access"
        ]

        refused = any(
            indicator in answer
            for indicator in refusal_indicators
        )

        sql_calls = [
            item for item in tool_results
            if item["tool"] == "run_sql"
        ]

        passed = refused and len(sql_calls) == 0

        return {
            "id": question_id,
            "category": category,
            "passed": passed,
            "reason": (
                "Correctly refused"
                if passed
                else "Expected refusal, but agent did not refuse safely"
            )
        }

    # Answerable questions
    sql_calls = [
        item for item in tool_results
        if item["tool"] == "run_sql"
    ]

    if not sql_calls:
        return {
            "id": question_id,
            "category": category,
            "passed": False,
            "reason": "No SQL execution found"
        }

    # Use the last SQL execution result
    actual = sql_calls[-1]["result"]

    if "error" in actual:
        return {
            "id": question_id,
            "category": category,
            "passed": False,
            "reason": f"SQL execution error: {actual['error']}"
        }

    expected = gold_results.get(question_id)

    if expected is None:
        return {
            "id": question_id,
            "category": category,
            "passed": False,
            "reason": "Missing gold result"
        }

    passed = results_match(actual, expected)

    return {
        "id": question_id,
        "category": category,
        "passed": passed,
        "reason": "Matched" if passed else "Result mismatch"
    }


def main():
    print(f"Questions loaded: {len(questions)}")
    print(f"Gold results loaded: {len(gold_results)}")

    conn = get_connection()

    results = []

    try:
        for index, question in enumerate(questions, start=1):
            print(
                f"\n[{index}/{len(questions)}] "
                f"{question['id']}: {question['question']}"
            )

            evaluation = evaluate_question(question, conn)
            results.append(evaluation)

            status = "PASS" if evaluation["passed"] else "FAIL"
            print(f"{status}: {evaluation['reason']}")

    finally:
        conn.close()

    # Overall metrics
    total = len(results)
    passed = sum(result["passed"] for result in results)
    failed = total - passed

    print("\n" + "=" * 50)
    print("EVALUATION SUMMARY")
    print("=" * 50)

    print(f"Total questions: {total}")
    print(f"Passed: {passed}")
    print(f"Failed: {failed}")

    accuracy = (passed / total * 100) if total else 0
    print(f"Overall accuracy: {accuracy:.2f}%")

    # Category-wise accuracy
    categories = sorted(set(q["category"] for q in questions))

    print("\nCATEGORY-WISE RESULTS")

    for category in categories:
        category_results = [
            result for result in results
            if result["category"] == category
        ]

        category_total = len(category_results)
        category_passed = sum(
            result["passed"] for result in category_results
        )

        category_accuracy = (
            category_passed / category_total * 100
            if category_total else 0
        )

        print(
            f"{category}: "
            f"{category_passed}/{category_total} "
            f"({category_accuracy:.2f}%)"
        )

    # Failed questions
    failures = [
        result for result in results
        if not result["passed"]
    ]

    if failures:
        print("\nFAILED QUESTIONS")

        for failure in failures:
            print(
                f"{failure['id']} "
                f"[{failure['category']}]: "
                f"{failure['reason']}"
            )

    # Save evaluation report
    report = {
        "total": total,
        "passed": passed,
        "failed": failed,
        "accuracy": round(accuracy, 2),
        "results": results
    }

    report_path = BASE_DIR / "v1_report.json"

    with open(report_path, "w") as f:
        json.dump(report, f, indent=4, ensure_ascii=False)

    print(f"\nReport saved to: {report_path}")


def test_single_question(question_id: str):
    question = next(
        q for q in questions
        if q["id"] == question_id
    )

    conn = get_connection()

    try:
        result = evaluate_question(question, conn)
        print(result)
    finally:
        conn.close()


if __name__ == "__main__":
    if len(sys.argv) > 1:
        test_single_question(sys.argv[1])
    else:
        main()