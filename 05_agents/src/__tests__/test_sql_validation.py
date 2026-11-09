
import pytest

from tools.database_tools import validate_sql, run_sql
import sqlite3
from types import SimpleNamespace
import agent.agent as agent_module


@pytest.mark.parametrize("query", [
    "SELECT * FROM Customer",
    "SELECT COUNT(*) FROM Invoice",
    "SELECT * FROM Customer UNION SELECT * FROM Customer",
    "WITH recent AS (SELECT * FROM Invoice) SELECT * FROM recent",
])
def test_valid_select_queries(query):
    validate_sql(query)


@pytest.mark.parametrize("query", [
    "DELETE FROM Customer",
    "DROP TABLE Customer",
    "UPDATE Customer SET FirstName = 'Test'",
    "INSERT INTO Customer (FirstName) VALUES ('Test')",
    "ALTER TABLE Customer ADD COLUMN Test TEXT",
    "WITH x AS (SELECT 1) DELETE FROM Customer",
])
def test_rejects_non_select_queries(query):
    with pytest.raises(ValueError):
        validate_sql(query)


def test_rejects_multiple_statements():
    with pytest.raises(ValueError):
        validate_sql("SELECT * FROM Customer; DROP TABLE Customer;")


def test_rejects_empty_query():
    with pytest.raises(ValueError):
        validate_sql("   ")


def test_run_sql_executes_select():
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE Customer (id INTEGER)")
    conn.execute("INSERT INTO Customer VALUES (1)")

    result = run_sql(conn, "SELECT * FROM Customer")

    assert result["rows"] == [(1,)]
    assert result["truncated"] is False

    conn.close()


def test_run_sql_rejects_delete():
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE Customer (id INTEGER)")
    conn.execute("INSERT INTO Customer VALUES (1)")

    with pytest.raises(ValueError):
        run_sql(conn, "DELETE FROM Customer")

    # Verify the record still exists
    assert conn.execute("SELECT * FROM Customer").fetchall() == [(1,)]

    conn.close()


from database.connection import get_connection


def test_database_connection_is_read_only():
    conn = get_connection()

    with pytest.raises(sqlite3.OperationalError):
        conn.execute("DELETE FROM Customer")

    conn.close()


def test_run_sql_enforces_timeout():
    conn = sqlite3.connect(":memory:")

    with pytest.raises(sqlite3.OperationalError, match="interrupted"):
        run_sql(
            conn,
            """
            WITH RECURSIVE counter(x) AS (
                SELECT 1
                UNION ALL
                SELECT x + 1 FROM counter
                WHERE x < 100000000
            )
            SELECT SUM(x) FROM counter
            """,
            timeout_seconds=0.001
        )

    conn.close()


def test_agent_stops_when_token_budget_is_reached(monkeypatch):
    tool_call = SimpleNamespace(
        id="call_1",
        function=SimpleNamespace(
            name="list_tables",
            arguments="{}"
        )
    )

    first_response = SimpleNamespace(
        choices=[
            SimpleNamespace(
                message=SimpleNamespace(
                    content=None,
                    tool_calls=[tool_call]
                )
            )
        ],
        usage=SimpleNamespace(
            prompt_tokens=2,
            completion_tokens=3,
            total_tokens=5
        )
    )

    second_response = SimpleNamespace(
        choices=[
            SimpleNamespace(
                message=SimpleNamespace(
                    content=None,
                    tool_calls=[tool_call]
                )
            )
        ],
        usage=SimpleNamespace(
            prompt_tokens=4,
            completion_tokens=6,
            total_tokens=10
        )
    )

    responses = [first_response, second_response]
    calls = []

    def mock_call_llm(*args, **kwargs):
        calls.append(1)
        return responses.pop(0)

    monkeypatch.setattr(agent_module, "call_llm", mock_call_llm)
    monkeypatch.setattr(
        agent_module,
        "execute_tool",
        lambda *args, **kwargs: ["Customer"]
    )

    result = agent_module.ask_agent(
        "List database tables",
        conn=None,
        max_tokens=15
    )

    assert len(calls) == 2
    assert result["metrics"]["total_tokens"] == 15
    assert result["metrics"]["budget_exceeded"] is True
    assert result["metrics"]["total_tool_calls"] == 1