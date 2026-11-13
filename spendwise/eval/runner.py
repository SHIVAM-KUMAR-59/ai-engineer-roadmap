import json
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel

from eval.cases.schema import EvaluationCase

CASES_PATH = Path(__file__).parent / "cases" / "cases.jsonl"
REPORTS_DIR = Path(__file__).parent / "reports"


class EvaluationResult(BaseModel):
    case_id: str
    category: str
    status: Literal["passed", "failed"]
    expected_answer: dict[str, Any]
    actual_answer: dict[str, Any] | None = None
    error: str | None = None


def load_evaluation_cases(
    path: Path = CASES_PATH,
) -> list[EvaluationCase]:
    cases: list[EvaluationCase] = []

    with path.open(encoding="utf-8") as file:
        for line_number, line in enumerate(file, start=1):
            if not line.strip():
                continue

            try:
                raw_case: dict[str, Any] = json.loads(line)
                case = EvaluationCase.model_validate(raw_case)
            except (json.JSONDecodeError, ValueError) as exc:
                raise ValueError(
                    f"Invalid evaluation case at line {line_number}: {exc}"
                ) from exc

            cases.append(case)

    return cases


def compare_answers(
    expected: dict[str, Any],
    actual: dict[str, Any],
) -> bool:
    return expected == actual


def evaluate_answer(
    case: EvaluationCase,
    actual_answer: dict[str, Any],
) -> EvaluationResult:
    passed = compare_answers(case.expected_answer, actual_answer)

    return EvaluationResult(
        case_id=case.id,
        category=case.category,
        status="passed" if passed else "failed",
        expected_answer=case.expected_answer,
        actual_answer=actual_answer,
    )


def summarize_results(
    results: list[EvaluationResult],
) -> dict[str, Any]:
    total = len(results)
    passed = sum(result.status == "passed" for result in results)
    failed = total - passed

    category_summary: dict[str, dict[str, int]] = {}

    for result in results:
        category = result.category

        if category not in category_summary:
            category_summary[category] = {
                "total": 0,
                "passed": 0,
                "failed": 0,
            }

        category_summary[category]["total"] += 1
        category_summary[category][result.status] += 1

    return {
        "total": total,
        "passed": passed,
        "failed": failed,
        "accuracy": round(passed / total, 4) if total else 0.0,
        "categories": category_summary,
    }


def export_report(
    results: list[EvaluationResult],
    output_path: Path | None = None,
) -> Path:
    if output_path is None:
        REPORTS_DIR.mkdir(parents=True, exist_ok=True)
        output_path = REPORTS_DIR / "latest.json"
    else:
        output_path.parent.mkdir(parents=True, exist_ok=True)

    report = {
        "summary": summarize_results(results),
        "results": [result.model_dump() for result in results],
    }

    output_path.write_text(
        json.dumps(report, indent=2),
        encoding="utf-8",
    )

    return output_path


if __name__ == "__main__":
    evaluation_cases = load_evaluation_cases()

    print(f"Loaded {len(evaluation_cases)} evaluation cases.")

    for case in evaluation_cases:
        print(f"{case.id}: {case.category}")
