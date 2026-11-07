import sqlite3
from pathlib import Path

import pytest

from tools.database_tools import describe_table, list_tables, run_sql


DATABASE_PATH = Path(__file__).resolve().parents[2] / "data" / "working" / "Chinook.sqlite"


@pytest.fixture
def conn():
    connection = sqlite3.connect(DATABASE_PATH)
    try:
        yield connection
    finally:
        connection.close()


def test_list_tables_returns_all_chinook_tables(conn):
    tables = list_tables(conn)

    assert len(tables) == 11
    assert "Artist" in tables
    assert "Invoice" in tables


def test_describe_invoice_returns_columns_and_foreign_keys(conn):
    description = describe_table(conn, "Invoice")

    assert description.name == "Invoice"
    assert len(description.columns) == 9
    assert len(description.foreign_keys) == 1
    assert description.foreign_keys[0].table == "Customer"


def test_describe_invalid_table_raises_value_error(conn):
    with pytest.raises(ValueError, match="Unknown table name"):
        describe_table(conn, "NotARealTable")


def test_run_sql_select_all_artist_returns_columns_and_rows(conn):
    result = run_sql(conn, "SELECT * FROM Artist")

    assert result["columns"] == ["ArtistId", "Name"]
    assert result["rows"][0] == (1, "AC/DC")
    assert len(result["rows"]) == 50
    assert result["truncated"] is True


def test_run_sql_truncates_results_over_50_rows(conn):
    result = run_sql(conn, "SELECT ArtistId FROM Artist")

    assert result["columns"] == ["ArtistId"]
    assert len(result["rows"]) == 50
    assert result["truncated"] is True


def test_run_sql_does_not_truncate_results_under_50_rows(conn):
    result = run_sql(conn, "SELECT ArtistId, Name FROM Artist WHERE ArtistId <= 3")

    assert result["columns"] == ["ArtistId", "Name"]
    assert len(result["rows"]) == 3
    assert result["truncated"] is False


def test_run_sql_does_not_truncate_exactly_50_rows(conn):
    result = run_sql(conn, "SELECT ArtistId, Name FROM Artist LIMIT 50")

    assert len(result["rows"]) == 50
    assert result["truncated"] is False


def test_run_sql_returns_columns_for_empty_result(conn):
    result = run_sql(conn, "SELECT ArtistId, Name FROM Artist WHERE 0")

    assert result == {
        "columns": ["ArtistId", "Name"],
        "rows": [],
        "truncated": False,
    }


def test_run_sql_returns_empty_result_shape_for_statement_without_rows(conn):
    result = run_sql(conn, "CREATE TEMP TABLE test_no_result (value INTEGER)")

    assert result == {"columns": [], "rows": [], "truncated": False}
