from uuid import uuid4

import pytest
from sqlalchemy.exc import IntegrityError

from app.db.models import Category, User


async def create_user(db_session, email):
    user = User(
        email=email,
        display_name="Test User",
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)
    return user


@pytest.mark.asyncio
async def test_create_category(db_session):
    user = await create_user(db_session, "category@example.com")

    category = Category(
        user_id=user.id,
        name="Food",
    )

    db_session.add(category)
    await db_session.commit()
    await db_session.refresh(category)

    assert category.id is not None
    assert category.user_id == user.id
    assert category.name == "Food"


@pytest.mark.asyncio
async def test_category_name_must_be_unique_per_user(db_session):
    user = await create_user(db_session, "unique@example.com")

    category1 = Category(user_id=user.id, name="Food")
    db_session.add(category1)
    await db_session.commit()

    category2 = Category(user_id=user.id, name="Food")
    db_session.add(category2)

    with pytest.raises(IntegrityError):
        await db_session.commit()

    await db_session.rollback()


@pytest.mark.asyncio
async def test_different_users_can_have_same_category_name(db_session):
    user1 = await create_user(db_session, "user1@example.com")
    user2 = await create_user(db_session, "user2@example.com")

    category1 = Category(user_id=user1.id, name="Food")
    category2 = Category(user_id=user2.id, name="Food")

    db_session.add_all([category1, category2])
    await db_session.commit()

    assert category1.id != category2.id


@pytest.mark.asyncio
async def test_category_requires_valid_user(db_session):
    category = Category(
        user_id=uuid4(),
        name="Food",
    )

    db_session.add(category)

    with pytest.raises(IntegrityError):
        await db_session.commit()

    await db_session.rollback()
