import pytest

from agent.tool_executor import execute_tool
from database.connection import get_connection


@pytest.fixture
def conn():
    connection = get_connection("data/original/Chinook.sqlite")
    yield connection
    connection.close()


def test_list_tables(conn):
    result = execute_tool("list_tables", {}, conn)

    assert isinstance(result, list)
    assert "Invoice" in result
    assert "Customer" in result


def test_describe_table(conn):
    result = execute_tool(
        "describe_table",
        {"table_name": "Invoice"},
        conn
    )

    assert result.name == "Invoice"
    assert len(result.columns) > 0


def test_run_sql(conn):
    result = execute_tool(
        "run_sql",
        {"query": "SELECT COUNT(*) AS total FROM Invoice"},
        conn
    )

    assert result["columns"] == ["total"]
    assert result["rows"][0][0] > 0
    assert result["truncated"] is False


def test_unknown_tool(conn):
    with pytest.raises(ValueError):
        execute_tool("unknown_tool", {}, conn)