"""SQLAlchemy query safety tests for database tool filters."""

from sqlalchemy.dialects import postgresql

from app.services.expenses import expense_query


def test_untrusted_filter_values_remain_bound_parameters() -> None:
    """SQL-looking search terms are bound as values and never become SQL syntax."""
    hostile = "x' OR 1=1; DROP TABLE expenses; --"
    statement = expense_query(search=hostile)
    compiled = statement.compile(
        dialect=postgresql.dialect(), compile_kwargs={"literal_binds": False}
    )
    sql = str(compiled).upper()
    assert sql.lstrip().startswith("SELECT")
    assert "DROP TABLE" not in sql
    assert "OR 1=1" not in sql
    assert any(hostile in value for value in compiled.params.values())


def test_sort_and_limit_capabilities_are_not_model_controlled_sql() -> None:
    """Assistant tool operations are constrained to typed operation names and limits."""
    from spendwise_ai.schemas import ToolArguments

    arguments = ToolArguments.model_validate({"tool": "top_expenses", "limit": 100})
    assert arguments.tool == "top_expenses"
    assert arguments.limit == 100
