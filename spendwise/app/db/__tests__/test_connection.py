import pytest
from sqlalchemy import text

from app.db.session import engine


@pytest.mark.asyncio
async def test_database_connection():
    async with engine.connect() as connection:
        result = await connection.execute(
            text("SELECT current_user, current_database()")
        )

        assert result.fetchone() == ("spendwise", "spendwise")
