from datetime import date
from uuid import uuid4

import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.db.models import Category, Expense, User


async def create_user(db_session):
    user = User(
        email="expense@example.com",
        display_name="Test User",
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)
    return user


async def create_category(db_session, user_id):
    category = Category(
        user_id=user_id,
        name="Food",
    )
    db_session.add(category)
    await db_session.commit()
    await db_session.refresh(category)
    return category


@pytest.mark.asyncio
async def test_create_expense(db_session):
    user = await create_user(db_session)
    category = await create_category(db_session, user.id)

    expense = Expense(
        user_id=user.id,
        amount_minor=25050,
        description="Lunch",
        merchant="Restaurant",
        category_id=category.id,
        spent_on=date(2026, 11, 11),
        payment_method="upi",
    )

    db_session.add(expense)
    await db_session.commit()
    await db_session.refresh(expense)

    assert expense.id is not None
    assert expense.user_id == user.id
    assert expense.amount_minor == 25050
    assert expense.description == "Lunch"
    assert expense.merchant == "Restaurant"
    assert expense.category_id == category.id
    assert expense.payment_method == "upi"
    assert expense.created_at is not None
    assert expense.updated_at is not None


@pytest.mark.asyncio
@pytest.mark.parametrize("amount", [0, -1, -100])
async def test_expense_amount_must_be_positive(db_session, amount):
    user = await create_user(db_session)

    expense = Expense(
        user_id=user.id,
        amount_minor=amount,
        description="Invalid expense",
        spent_on=date.today(),
        payment_method="cash",
    )

    db_session.add(expense)

    with pytest.raises(IntegrityError):
        await db_session.commit()

    await db_session.rollback()


@pytest.mark.asyncio
@pytest.mark.parametrize("description", ["", "x" * 301])
async def test_expense_description_length(db_session, description):
    user = await create_user(db_session)

    expense = Expense(
        user_id=user.id,
        amount_minor=1000,
        description=description,
        spent_on=date.today(),
        payment_method="cash",
    )

    db_session.add(expense)

    with pytest.raises(IntegrityError):
        await db_session.commit()

    await db_session.rollback()


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "payment_method",
    ["upi", "card", "cash", "netbanking", "other"],
)
async def test_valid_payment_methods(db_session, payment_method):
    user = await create_user(db_session)

    expense = Expense(
        user_id=user.id,
        amount_minor=1000,
        description="Test expense",
        spent_on=date.today(),
        payment_method=payment_method,
    )

    db_session.add(expense)
    await db_session.commit()

    assert expense.payment_method == payment_method


@pytest.mark.asyncio
async def test_invalid_payment_method_rejected(db_session):
    user = await create_user(db_session)

    expense = Expense(
        user_id=user.id,
        amount_minor=1000,
        description="Test expense",
        spent_on=date.today(),
        payment_method="crypto",
    )

    db_session.add(expense)

    with pytest.raises(IntegrityError):
        await db_session.commit()

    await db_session.rollback()


@pytest.mark.asyncio
async def test_expense_requires_valid_user(db_session):
    expense = Expense(
        user_id=uuid4(),
        amount_minor=1000,
        description="Test expense",
        spent_on=date.today(),
        payment_method="cash",
    )

    db_session.add(expense)

    with pytest.raises(IntegrityError):
        await db_session.commit()

    await db_session.rollback()


@pytest.mark.asyncio
async def test_expense_requires_valid_category(db_session):
    user = await create_user(db_session)

    expense = Expense(
        user_id=user.id,
        amount_minor=1000,
        description="Test expense",
        category_id=uuid4(),
        spent_on=date.today(),
        payment_method="cash",
    )

    db_session.add(expense)

    with pytest.raises(IntegrityError):
        await db_session.commit()

    await db_session.rollback()


@pytest.mark.asyncio
async def test_deleting_category_sets_expense_category_to_null(db_session):
    user = await create_user(db_session)
    category = await create_category(db_session, user.id)

    expense = Expense(
        user_id=user.id,
        amount_minor=1000,
        description="Lunch",
        category_id=category.id,
        spent_on=date.today(),
        payment_method="upi",
    )

    db_session.add(expense)
    await db_session.commit()

    await db_session.delete(category)
    await db_session.commit()

    await db_session.refresh(expense)

    assert expense.category_id is None


@pytest.mark.asyncio
async def test_deleting_user_cascades_to_expenses(db_session):
    user = await create_user(db_session)

    expense = Expense(
        user_id=user.id,
        amount_minor=1000,
        description="Lunch",
        spent_on=date.today(),
        payment_method="cash",
    )

    db_session.add(expense)
    await db_session.commit()

    expense_id = expense.id

    await db_session.delete(user)
    await db_session.commit()

    result = await db_session.execute(select(Expense).where(Expense.id == expense_id))

    assert result.scalar_one_or_none() is None
