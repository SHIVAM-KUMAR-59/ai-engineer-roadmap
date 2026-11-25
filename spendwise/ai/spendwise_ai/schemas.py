"""Validated natural-language answer and tool argument contracts."""

from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, Field


class QuestionRequest(BaseModel):
    """A user question submitted to the spending assistant."""

    question: str = Field(min_length=3, max_length=2000)


class AnswerValue(BaseModel):
    """Machine-readable numeric result, when a question has one."""

    amount_minor: int | None = None
    count: int | None = None
    currency: str = "INR"
    label: str | None = None
    previous_amount_minor: int | None = None
    change_minor: int | None = None


class SupportingExpense(BaseModel):
    """Compact expense evidence returned alongside the answer."""

    id: UUID
    amount_minor: int
    description: str
    category: str | None
    merchant: str | None
    expense_date: str


class AgentResponse(BaseModel):
    """Stable assistant response schema for UI, replay, and evaluation."""

    status: Literal["answered", "cannot_answer"]
    answer_value: AnswerValue | None
    answer_text: str
    queries_run: list[str] = Field(default_factory=list)
    steps: list[str] = Field(default_factory=list)
    tokens: int = 0
    cost: float = 0.0
    latency_ms: int = 0
    supporting_expenses: list[SupportingExpense] = Field(default_factory=list)
    trace_id: str


class ToolArguments(BaseModel):
    """Allowlisted filters the language model may pass to database tools."""

    tool: Literal["aggregate", "top_expenses", "search_expenses"]
    date_from: str | None = None
    date_to: str | None = None
    category: str | None = Field(default=None, max_length=100)
    merchant: str | None = Field(default=None, max_length=255)
    search: str | None = Field(default=None, max_length=100)
    limit: int = Field(default=10, ge=1, le=100)
    min_amount_minor: int | None = Field(default=None, ge=0)
    extra: dict[str, Any] = Field(default_factory=dict)


class WordingResponse(BaseModel):
    """Short language-model phrasing that contains no computed numeric claims."""

    answer_text: str = Field(min_length=1, max_length=240)
