from typing import Any, Literal

from pydantic import BaseModel, Field

EvaluationCategory = Literal[
    "aggregation",
    "filtering",
    "comparison",
    "trend",
    "recurring",
    "anomaly",
    "adversarial",
]


class EvaluationCase(BaseModel):
    id: str
    user_id: str
    question: str
    category: EvaluationCategory
    expected_answer: dict[str, Any]
    expected_expense_ids: list[str] = Field(default_factory=list)
