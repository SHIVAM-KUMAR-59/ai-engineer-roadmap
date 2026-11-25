"""Database tool interface implemented by the FastAPI host application."""

from typing import Protocol

from pydantic import BaseModel

from spendwise_ai.schemas import AnswerValue, SupportingExpense, ToolArguments


class ToolResult(BaseModel):
    """Ground truth returned by one allowlisted database operation."""

    value: AnswerValue | None
    supporting_expenses: list[SupportingExpense]
    operation: str


class ExpenseTools(Protocol):
    """Interface separating language-model planning from database access."""

    async def execute(self, arguments: ToolArguments) -> ToolResult:
        """Run one validated tool against stored expense rows."""
