"""SQLAlchemy declarative base and shared timestamp behavior."""

from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Metadata root used by Alembic migrations and application models."""
