"""HTTP endpoints for expense creation, retrieval, modification, and deletion."""

from datetime import date
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.schemas.expense import ExpenseCreate, ExpensePage, ExpenseRead, ExpenseUpdate
from app.services import expenses as service

router = APIRouter(prefix="/api/expenses", tags=["expenses"])


@router.get("/summary")
async def summary(db: AsyncSession = Depends(get_db)) -> dict[str, object]:
    """Return dashboard totals calculated directly from database records."""
    return await service.dashboard_summary(db, date.today())


@router.post("", response_model=ExpenseRead, status_code=status.HTTP_201_CREATED)
async def create_expense(
    payload: ExpenseCreate, db: AsyncSession = Depends(get_db)
) -> ExpenseRead:
    """Create and return one expense."""
    return await service.create_expense(db, payload)


@router.get("", response_model=ExpensePage)
async def list_expenses(
    db: AsyncSession = Depends(get_db),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    date_from: date | None = None,
    date_to: date | None = None,
    category: str | None = Query(None, max_length=100),
    merchant: str | None = Query(None, max_length=255),
    search: str | None = Query(None, max_length=200),
    sort: str = Query(
        "expense_date", pattern="^(expense_date|amount_minor|created_at|merchant)$"
    ),
    order: str = Query("desc", pattern="^(asc|desc)$"),
) -> ExpensePage:
    """List expenses with bounded pagination, filters, and allowlisted sorting."""
    if date_from and date_to and date_from > date_to:
        raise HTTPException(
            status_code=422, detail="date_from must be on or before date_to"
        )
    items, total = await service.list_expenses(
        db,
        page=page,
        page_size=page_size,
        date_from=date_from,
        date_to=date_to,
        category=category,
        merchant=merchant,
        search=search,
        sort=sort,
        order=order,
    )
    return ExpensePage(items=items, total=total, page=page, page_size=page_size)


@router.get("/{expense_id}", response_model=ExpenseRead)
async def read_expense(
    expense_id: UUID, db: AsyncSession = Depends(get_db)
) -> ExpenseRead:
    """Return one expense or a standard 404 response."""
    expense = await service.get_expense(db, expense_id)
    if expense is None:
        raise HTTPException(status_code=404, detail="Expense not found")
    return expense


@router.patch("/{expense_id}", response_model=ExpenseRead)
async def patch_expense(
    expense_id: UUID, payload: ExpenseUpdate, db: AsyncSession = Depends(get_db)
) -> ExpenseRead:
    """Update supplied fields on one expense."""
    expense = await service.get_expense(db, expense_id)
    if expense is None:
        raise HTTPException(status_code=404, detail="Expense not found")
    return await service.update_expense(db, expense, payload)


@router.delete("/{expense_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_expense(
    expense_id: UUID, db: AsyncSession = Depends(get_db)
) -> Response:
    """Delete one expense, returning 404 when it does not exist."""
    expense = await service.get_expense(db, expense_id)
    if expense is None:
        raise HTTPException(status_code=404, detail="Expense not found")
    await service.delete_expense(db, expense)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
