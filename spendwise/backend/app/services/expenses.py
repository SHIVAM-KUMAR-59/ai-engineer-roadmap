"""Expense CRUD and list query operations."""

from datetime import date
from uuid import UUID

from sqlalchemy import Select, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.expense import Expense
from app.schemas.expense import ExpenseCreate, ExpenseUpdate


def expense_query(
    *,
    date_from: date | None = None,
    date_to: date | None = None,
    category: str | None = None,
    merchant: str | None = None,
    search: str | None = None,
    min_amount_minor: int | None = None,
) -> Select[tuple[Expense]]:
    """Build the shared, parameterized filtered expense query."""
    query = select(Expense)
    if date_from:
        query = query.where(Expense.expense_date >= date_from)
    if date_to:
        query = query.where(Expense.expense_date <= date_to)
    if category:
        query = query.where(func.lower(Expense.category) == category.strip().lower())
    if merchant:
        query = query.where(Expense.merchant.ilike(f"%{merchant.strip()}%"))
    if min_amount_minor is not None:
        query = query.where(Expense.amount_minor > min_amount_minor)
    if search:
        term = search.strip()
        synonyms = {"coffee": ("coffee", "chai", "cold brew", "espresso", "latte")}
        patterns = [f"%{word}%" for word in synonyms.get(term.lower(), (term,))]
        query = query.where(
            or_(
                *(
                    column.ilike(pattern)
                    for column in (Expense.description, Expense.notes, Expense.merchant)
                    for pattern in patterns
                )
            )
        )
    return query


async def list_expenses(
    session: AsyncSession,
    *,
    page: int = 1,
    page_size: int = 20,
    date_from: date | None = None,
    date_to: date | None = None,
    category: str | None = None,
    merchant: str | None = None,
    search: str | None = None,
    sort: str = "expense_date",
    order: str = "desc",
) -> tuple[list[Expense], int]:
    """Return a bounded page of expenses and its total matching count."""
    filters = dict(
        date_from=date_from,
        date_to=date_to,
        category=category,
        merchant=merchant,
        search=search,
    )
    count = await session.scalar(
        select(func.count()).select_from(expense_query(**filters).subquery())
    )
    columns = {
        "expense_date": Expense.expense_date,
        "amount_minor": Expense.amount_minor,
        "created_at": Expense.created_at,
        "merchant": Expense.merchant,
    }
    column = columns[sort]
    ordering = column.asc() if order == "asc" else column.desc()
    statement = (
        expense_query(**filters)
        .order_by(ordering, Expense.id)
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    rows = list((await session.scalars(statement)).all())
    return rows, int(count or 0)


async def create_expense(session: AsyncSession, payload: ExpenseCreate) -> Expense:
    """Persist a validated expense and return its populated row."""
    expense = Expense(**payload.model_dump())
    session.add(expense)
    await session.commit()
    await session.refresh(expense)
    return expense


async def get_expense(session: AsyncSession, expense_id: UUID) -> Expense | None:
    """Find one expense by UUID, returning ``None`` when absent."""
    return await session.get(Expense, expense_id)


async def update_expense(
    session: AsyncSession, expense: Expense, payload: ExpenseUpdate
) -> Expense:
    """Apply supplied fields, commit the update, and refresh server timestamps."""
    for name, value in payload.model_dump(exclude_unset=True).items():
        setattr(expense, name, value)
    await session.commit()
    await session.refresh(expense)
    return expense


async def delete_expense(session: AsyncSession, expense: Expense) -> None:
    """Delete an expense and commit the transaction."""
    await session.delete(expense)
    await session.commit()


async def dashboard_summary(session: AsyncSession, today: date) -> dict[str, object]:
    """Return all-time/month totals, category totals, and recent expenses."""
    start = today.replace(day=1)
    all_total = await session.scalar(
        select(func.coalesce(func.sum(Expense.amount_minor), 0))
    )
    all_count = await session.scalar(select(func.count()).select_from(Expense))
    month_total = await session.scalar(
        select(func.coalesce(func.sum(Expense.amount_minor), 0)).where(
            Expense.expense_date >= start, Expense.expense_date <= today
        )
    )
    categories = await session.execute(
        select(Expense.category, func.sum(Expense.amount_minor), func.count(Expense.id))
        .group_by(Expense.category)
        .order_by(func.sum(Expense.amount_minor).desc())
    )
    recent = list(
        (
            await session.scalars(
                select(Expense).order_by(Expense.expense_date.desc()).limit(8)
            )
        ).all()
    )
    return {
        "total_minor": int(all_total or 0),
        "expense_count": int(all_count or 0),
        "month_minor": int(month_total or 0),
        "categories": [
            {
                "category": name or "Uncategorized",
                "amount_minor": int(amount),
                "count": count,
            }
            for name, amount, count in categories
        ],
        "recent": recent,
    }
