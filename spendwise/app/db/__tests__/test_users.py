from uuid import UUID

import pytest
from sqlalchemy.exc import IntegrityError

from app.db.models import User


@pytest.mark.asyncio
async def test_create_user(db_session):
    user = User(
        email="shivam@example.com",
        display_name="Shivam Kumar",
    )

    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)

    assert isinstance(user.id, UUID)
    assert user.email == "shivam@example.com"
    assert user.display_name == "Shivam Kumar"
    assert user.timezone == "Asia/Kolkata"
    assert user.created_at is not None


@pytest.mark.asyncio
async def test_user_email_must_be_unique(db_session):
    user1 = User(
        email="duplicate@example.com",
        display_name="User One",
    )
    db_session.add(user1)
    await db_session.commit()

    user2 = User(
        email="duplicate@example.com",
        display_name="User Two",
    )
    db_session.add(user2)

    with pytest.raises(IntegrityError):
        await db_session.commit()

    await db_session.rollback()
