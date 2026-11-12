import argparse
import asyncio
import json
from datetime import date
from pathlib import Path
from typing import Any
from uuid import UUID

from sqlalchemy import delete, func, insert, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.db.models import Category, Expense, User
from app.db.session import SessionLocal

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_SNAPSHOT_DIR = PROJECT_ROOT / "data" / "snapshots"

BATCH_SIZE = 500


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        raise FileNotFoundError(f"Snapshot file not found: {path}")

    records: list[dict[str, Any]] = []

    with path.open("r", encoding="utf-8") as file:
        for line_number, line in enumerate(file, start=1):
            if not line.strip():
                continue

            try:
                record = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(
                    f"Invalid JSON in {path.name}, line {line_number}"
                ) from exc

            if not isinstance(record, dict):
                raise ValueError(
                    f"Expected JSON object in {path.name}, line {line_number}"
                )

            records.append(record)

    return records


def load_snapshot_files(
    snapshot_dir: Path = DEFAULT_SNAPSHOT_DIR,
) -> tuple[
    list[dict[str, Any]],
    list[dict[str, Any]],
    list[dict[str, Any]],
]:
    users = read_jsonl(snapshot_dir / "users.jsonl")
    categories = read_jsonl(snapshot_dir / "categories.jsonl")
    expenses = read_jsonl(snapshot_dir / "expenses.jsonl")

    return users, categories, expenses


def prepare_users(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [
        {
            "id": UUID(record["id"]),
            "email": record["email"],
            "display_name": record["display_name"],
            "timezone": record["timezone"],
        }
        for record in records
    ]


def prepare_categories(
    records: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    return [
        {
            "id": UUID(record["id"]),
            "user_id": UUID(record["user_id"]),
            "name": record["name"],
        }
        for record in records
    ]


def prepare_expenses(
    records: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    return [
        {
            "id": UUID(record["id"]),
            "user_id": UUID(record["user_id"]),
            "amount_minor": record["amount_minor"],
            "description": record["description"],
            "merchant": record.get("merchant"),
            "category_id": (
                UUID(record["category_id"])
                if record.get("category_id") is not None
                else None
            ),
            "spent_on": date.fromisoformat(record["spent_on"]),
            "payment_method": record["payment_method"],
        }
        for record in records
    ]


async def get_row_count(
    session: AsyncSession,
    model: type[User] | type[Category] | type[Expense],
) -> int:
    result = await session.scalar(select(func.count()).select_from(model))
    return result or 0


async def insert_batches(
    session: AsyncSession,
    model: type[User] | type[Category] | type[Expense],
    records: list[dict[str, Any]],
    batch_size: int = BATCH_SIZE,
) -> None:
    if batch_size < 1:
        raise ValueError("batch_size must be greater than zero")

    for start in range(0, len(records), batch_size):
        batch = records[start : start + batch_size]
        await session.execute(insert(model), batch)


async def load_dataset(
    snapshot_dir: Path = DEFAULT_SNAPSHOT_DIR,
    reset: bool = False,
    batch_size: int = BATCH_SIZE,
    session_factory: async_sessionmaker[AsyncSession] = SessionLocal,
) -> dict[str, int]:
    if batch_size < 1:
        raise ValueError("batch_size must be greater than zero")

    raw_users, raw_categories, raw_expenses = load_snapshot_files(snapshot_dir)

    users = prepare_users(raw_users)
    categories = prepare_categories(raw_categories)
    expenses = prepare_expenses(raw_expenses)

    async with session_factory() as session:
        async with session.begin():
            before = {
                "users": await get_row_count(session, User),
                "categories": await get_row_count(session, Category),
                "expenses": await get_row_count(session, Expense),
            }

            if reset:
                await session.execute(delete(Expense))
                await session.execute(delete(Category))
                await session.execute(delete(User))

                before = {
                    "users": 0,
                    "categories": 0,
                    "expenses": 0,
                }

            await insert_batches(session, User, users, batch_size)
            await insert_batches(session, Category, categories, batch_size)
            await insert_batches(session, Expense, expenses, batch_size)

            after = {
                "users": await get_row_count(session, User),
                "categories": await get_row_count(session, Category),
                "expenses": await get_row_count(session, Expense),
            }

            expected = {
                "users": len(users),
                "categories": len(categories),
                "expenses": len(expenses),
            }

            inserted = {table: after[table] - before[table] for table in expected}

            if inserted != expected:
                raise RuntimeError(
                    f"Row count mismatch. Expected {expected}, inserted {inserted}"
                )

    return inserted


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Load synthetic expense snapshots into PostgreSQL."
    )

    parser.add_argument(
        "--reset",
        action="store_true",
        help="Delete existing users, categories, and expenses before loading.",
    )

    parser.add_argument(
        "--snapshot-dir",
        type=Path,
        default=DEFAULT_SNAPSHOT_DIR,
        help="Directory containing the generated JSONL snapshots.",
    )

    parser.add_argument(
        "--batch-size",
        type=int,
        default=BATCH_SIZE,
        help="Number of records inserted per batch.",
    )

    args = parser.parse_args()

    async def run() -> None:
        try:
            counts = await load_dataset(
                snapshot_dir=args.snapshot_dir,
                reset=args.reset,
                batch_size=args.batch_size,
            )

            print("Dataset loaded successfully.")
            print(f"Users: {counts['users']}")
            print(f"Categories: {counts['categories']}")
            print(f"Expenses: {counts['expenses']}")

        finally:
            from app.db.session import engine

            await engine.dispose()

    asyncio.run(run())


if __name__ == "__main__":
    main()
