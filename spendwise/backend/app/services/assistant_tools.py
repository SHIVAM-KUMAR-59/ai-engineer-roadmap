"""Parameterized read-only spending tools implementing the AI package contract."""

from datetime import date

from spendwise_ai.schemas import AnswerValue, SupportingExpense, ToolArguments
from spendwise_ai.tools import ToolResult
from sqlalchemy import Select, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.expense import Expense
from app.services.expenses import expense_query


class DatabaseExpenseTools:
    """Expose a bounded, allowlisted set of SELECT operations to the agent."""

    def __init__(self, session: AsyncSession) -> None:
        """Store the request-scoped session used for this one assistant call."""
        self.session = session

    async def execute(self, arguments: ToolArguments) -> ToolResult:
        """Run one aggregate, ranking, or matching query without model SQL."""
        start = date.fromisoformat(arguments.date_from) if arguments.date_from else None
        end = date.fromisoformat(arguments.date_to) if arguments.date_to else None
        filters = {
            "date_from": start,
            "date_to": end,
            "category": arguments.category,
            "merchant": arguments.merchant,
            "search": arguments.search if arguments.tool == "search_expenses" else None,
            "min_amount_minor": arguments.min_amount_minor,
        }
        query = expense_query(**filters)
        if arguments.extra.get("comparison"):
            previous_from = date.fromisoformat(arguments.extra["previous_from"])
            previous_to = date.fromisoformat(arguments.extra["previous_to"])
            previous_query = expense_query(
                **{**filters, "date_from": previous_from, "date_to": previous_to}
            )
            current_total, current_count = await self._sum_and_count(query)
            previous_total, _ = await self._sum_and_count(previous_query)
            value = AnswerValue(
                amount_minor=current_total,
                count=current_count,
                label="This month vs last month",
                previous_amount_minor=previous_total,
                change_minor=current_total - previous_total,
            )
            rows = await self._records(query)
            return self._result(value, rows, "compare_months")
        if arguments.extra.get("average"):
            filtered = query.subquery()
            bounds = await self.session.execute(
                select(
                    func.min(filtered.c.expense_date),
                    func.max(filtered.c.expense_date),
                ).select_from(filtered)
            )
            earliest, latest = bounds.one()
            if earliest is None or latest is None:
                return ToolResult(
                    value=None,
                    supporting_expenses=[],
                    operation="average_monthly",
                )
            months = (
                (latest.year - earliest.year) * 12 + latest.month - earliest.month + 1
            )
            total = await self.session.scalar(
                select(func.coalesce(func.sum(filtered.c.amount_minor), 0)).select_from(
                    filtered
                )
            )
            value = AnswerValue(
                amount_minor=round(int(total or 0) / months),
                count=months,
                label="Average per calendar month",
            )
            return self._result(value, await self._records(query), "average_monthly")
        if arguments.extra.get("top_category"):
            filtered = query.subquery()
            grouped = await self.session.execute(
                select(
                    filtered.c.category,
                    func.sum(filtered.c.amount_minor),
                    func.count(filtered.c.id),
                )
                .group_by(filtered.c.category)
                .order_by(
                    func.sum(filtered.c.amount_minor).desc(), filtered.c.category.asc()
                )
                .limit(1)
            )
            found = grouped.first()
            if found is None:
                return ToolResult(
                    value=None,
                    supporting_expenses=[],
                    operation="largest_category",
                )
            name, amount, count = found
            evidence_query = query.where(
                Expense.category.is_(None) if name is None else Expense.category == name
            )
            value = AnswerValue(
                amount_minor=int(amount),
                count=int(count),
                label=name or "Uncategorized",
            )
            return self._result(
                value, await self._records(evidence_query), "largest_category"
            )
        if arguments.tool == "top_expenses":
            rows = list(
                (
                    await self.session.scalars(
                        query.order_by(
                            Expense.amount_minor.desc(), Expense.id.asc()
                        ).limit(arguments.limit)
                    )
                ).all()
            )
            value = AnswerValue(
                amount_minor=sum(row.amount_minor for row in rows),
                count=len(rows),
                label=f"Top {len(rows)} expenses",
            )
            return self._result(value, rows, "top_expenses")
        total, count = await self._sum_and_count(query)
        value = AnswerValue(amount_minor=total, count=count)
        return self._result(value, await self._records(query), "aggregate_expenses")

    async def _sum_and_count(self, query: Select) -> tuple[int, int]:
        """Aggregate over a filtered subquery to preserve its predicates."""
        filtered = query.subquery()
        total = await self.session.scalar(
            select(func.coalesce(func.sum(filtered.c.amount_minor), 0)).select_from(
                filtered
            )
        )
        count = await self.session.scalar(select(func.count()).select_from(filtered))
        return int(total or 0), int(count or 0)

    async def _records(self, query: Select) -> list[Expense]:
        """Return at most 100 newest rows as bounded answer evidence."""
        return list(
            (
                await self.session.scalars(
                    query.order_by(Expense.expense_date.desc(), Expense.id.asc()).limit(
                        100
                    )
                )
            ).all()
        )

    @staticmethod
    def _result(value: AnswerValue, rows: list[Expense], operation: str) -> ToolResult:
        """Convert ORM rows to the AI package's compact evidence contract."""
        evidence = [
            SupportingExpense(
                id=row.id,
                amount_minor=row.amount_minor,
                description=row.description,
                category=row.category,
                merchant=row.merchant,
                expense_date=row.expense_date.isoformat(),
            )
            for row in rows[:20]
        ]
        return ToolResult(
            value=value, supporting_expenses=evidence, operation=operation
        )
