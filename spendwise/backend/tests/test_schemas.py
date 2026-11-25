"""Tests for the public expense contract."""

from datetime import date

import pytest
from pydantic import ValidationError

from app.schemas.expense import ExpenseCreate


def test_expense_create_strips_description_and_requires_positive_amount() -> None:
    """Expense payloads reject invalid money and normalize required text."""
    expense = ExpenseCreate(
        amount_minor=24950, description="  Lunch  ", expense_date=date(2026, 11, 1)
    )
    assert expense.description == "Lunch"
    with pytest.raises(ValidationError):
        ExpenseCreate(amount_minor=0, description="Lunch", expense_date=date.today())


def test_expense_update_rejects_null_required_fields() -> None:
    """A partial update cannot replace a required persisted value with null."""
    from app.schemas.expense import ExpenseUpdate

    with pytest.raises(ValidationError):
        ExpenseUpdate(description=None)
