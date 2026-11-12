import json
from pathlib import Path
from uuid import uuid4

import pytest
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.db.loader import load_dataset
from app.db.models import Category, Expense, User


@pytest.fixture
def snapshot_dir(tmp_path: Path) -> Path:
    user_id = str(uuid4())
    category_id = str(uuid4())

    users = [
        {
            "id": user_id,
            "email": "student@example.test",
            "display_name": "Student",
            "timezone": "Asia/Kolkata",
        }
    ]

    categories = [
        {
            "id": category_id,
            "user_id": user_id,
            "name": "Food",
        }
    ]

    expenses = [
        {
            "id": str(uuid4()),
            "user_id": user_id,
            "amount_minor": 25000,
            "description": "Lunch at restaurant",
            "merchant": "Restaurant",
            "category_id": category_id,
            "spent_on": "2026-06-15",
            "payment_method": "upi",
        },
        {
            "id": str(uuid4()),
            "user_id": user_id,
            "amount_minor": 500,
            "description": "Uncategorized expense",
            "merchant": "Local Shop",
            "category_id": None,
            "spent_on": "2026-06-16",
            "payment_method": "cash",
        },
    ]

    files = {
        "users.jsonl": users,
        "categories.jsonl": categories,
        "expenses.jsonl": expenses,
    }

    for filename, records in files.items():
        path = tmp_path / filename
        with path.open("w", encoding="utf-8") as file:
            for record in records:
                file.write(json.dumps(record) + "\n")

    return tmp_path


@pytest.fixture
def test_session_factory(db_engine):
    return async_sessionmaker(
        bind=db_engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )


async def get_count(session: AsyncSession, model: type) -> int:
    result = await session.scalar(select(func.count()).select_from(model))
    return result or 0


@pytest.mark.asyncio
async def test_load_dataset_inserts_records(
    snapshot_dir,
    test_session_factory,
):
    inserted = await load_dataset(
        snapshot_dir=snapshot_dir,
        session_factory=test_session_factory,
        batch_size=1,
    )

    assert inserted == {
        "users": 1,
        "categories": 1,
        "expenses": 2,
    }

    async with test_session_factory() as session:
        assert await get_count(session, User) == 1
        assert await get_count(session, Category) == 1
        assert await get_count(session, Expense) == 2

        expenses = (await session.scalars(select(Expense))).all()

        assert len(expenses) == 2
        assert sum(expense.category_id is None for expense in expenses) == 1


@pytest.mark.asyncio
async def test_load_dataset_without_reset_rejects_duplicates(
    snapshot_dir,
    test_session_factory,
):
    await load_dataset(
        snapshot_dir=snapshot_dir,
        session_factory=test_session_factory,
    )

    with pytest.raises(IntegrityError):
        await load_dataset(
            snapshot_dir=snapshot_dir,
            session_factory=test_session_factory,
        )

    async with test_session_factory() as session:
        assert await get_count(session, User) == 1
        assert await get_count(session, Category) == 1
        assert await get_count(session, Expense) == 2


@pytest.mark.asyncio
async def test_load_dataset_with_reset_replaces_records(
    snapshot_dir,
    test_session_factory,
):
    await load_dataset(
        snapshot_dir=snapshot_dir,
        session_factory=test_session_factory,
    )

    inserted = await load_dataset(
        snapshot_dir=snapshot_dir,
        reset=True,
        session_factory=test_session_factory,
    )

    assert inserted == {
        "users": 1,
        "categories": 1,
        "expenses": 2,
    }

    async with test_session_factory() as session:
        assert await get_count(session, User) == 1
        assert await get_count(session, Category) == 1
        assert await get_count(session, Expense) == 2


@pytest.mark.asyncio
async def test_invalid_batch_size(
    snapshot_dir,
    test_session_factory,
):
    with pytest.raises(ValueError, match="batch_size"):
        await load_dataset(
            snapshot_dir=snapshot_dir,
            batch_size=0,
            session_factory=test_session_factory,
        )


@pytest.mark.asyncio
async def test_missing_snapshot_file(
    tmp_path,
    test_session_factory,
):
    with pytest.raises(FileNotFoundError):
        await load_dataset(
            snapshot_dir=tmp_path,
            session_factory=test_session_factory,
        )
