"""Validated expense API payloads and responses."""

from datetime import date, datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class ExpenseFields(BaseModel):
    """Fields shared by expense creation and partial update payloads."""

    amount_minor: int = Field(gt=0, le=9_000_000_000_000_000)
    description: str = Field(min_length=1, max_length=10_000)
    category: str | None = Field(default=None, max_length=100)
    merchant: str | None = Field(default=None, max_length=255)
    expense_date: date
    notes: str | None = Field(default=None, max_length=10_000)

    @field_validator("description")
    @classmethod
    def nonempty_description(cls, value: str) -> str:
        """Reject descriptions containing only whitespace."""
        normalized = value.strip()
        if not normalized:
            raise ValueError("Description cannot be blank")
        return normalized

    @field_validator("category", "merchant", "notes")
    @classmethod
    def normalize_optional_text(cls, value: str | None) -> str | None:
        """Trim optional text and store blank strings as null."""
        if value is None:
            return None
        return value.strip() or None


class ExpenseCreate(ExpenseFields):
    """Complete payload required to create an expense."""


class ExpenseUpdate(BaseModel):
    """Sparse payload used to update only explicitly supplied fields."""

    amount_minor: int | None = Field(default=None, gt=0, le=9_000_000_000_000_000)
    description: str | None = Field(default=None, min_length=1, max_length=10_000)
    category: str | None = Field(default=None, max_length=100)
    merchant: str | None = Field(default=None, max_length=255)
    expense_date: date | None = None
    notes: str | None = Field(default=None, max_length=10_000)

    @field_validator("description")
    @classmethod
    def nonempty_description(cls, value: str | None) -> str | None:
        """Reject whitespace-only description updates."""
        if value is None:
            return value
        value = value.strip()
        if not value:
            raise ValueError("Description cannot be blank")
        return value

    @model_validator(mode="after")
    def require_changes(self) -> "ExpenseUpdate":
        """Require at least one field so empty PATCH requests are explicit errors."""
        if not self.model_fields_set:
            raise ValueError("At least one field must be supplied")
        for required in ("amount_minor", "description", "expense_date"):
            if required in self.model_fields_set and getattr(self, required) is None:
                raise ValueError(f"{required} cannot be null")
        return self


class ExpenseRead(ExpenseFields):
    """Expense returned by the API, including generated identifiers and times."""

    id: UUID
    created_at: datetime
    updated_at: datetime
    model_config = ConfigDict(from_attributes=True)


class ExpensePage(BaseModel):
    """Paginated expense collection with a total count."""

    items: list[ExpenseRead]
    total: int
    page: int
    page_size: int
