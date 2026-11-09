import sqlite3
import sqlglot
import time

from sqlglot import exp

from database.schema_reader import read_schema, describe_table as read_table_description
from models.schema import TableSchema

def list_tables(conn: sqlite3.Connection) -> list[str]:
    table_names = read_schema(conn)
    return table_names


def describe_table(conn: sqlite3.Connection, table_name: str) -> TableSchema:
    return read_table_description(conn, table_name)


def validate_sql(sql: str) -> None:
    if not isinstance(sql, str) or not sql.strip():
        raise ValueError("SQL query cannot be empty.")

    try:
        statements = sqlglot.parse(sql, read="sqlite")
    except sqlglot.errors.ParseError as e:
        raise ValueError(f"Invalid SQL syntax: {e}")

    # Reject empty or multiple statements
    if len(statements) != 1 or statements[0] is None:
        raise ValueError("Exactly one SQL statement is allowed.")

    expression = statements[0]

    # Allow SELECT and compound SELECT queries (UNION, INTERSECT, EXCEPT)
    if not isinstance(expression, (exp.Select, exp.SetOperation)):
        raise ValueError("Only SELECT queries are allowed.")
    
    
def run_sql(
    conn: sqlite3.Connection,
    sql: str,
    timeout_seconds: float = 5.0
) -> dict:
    validate_sql(sql)

    if timeout_seconds <= 0:
        raise ValueError("Timeout must be greater than zero.")

    deadline = time.monotonic() + timeout_seconds

    def progress_handler():
        return int(time.monotonic() >= deadline)

    conn.set_progress_handler(progress_handler, 1000)

    try:
        cursor = conn.execute(sql)

        if cursor.description is None:
            return {
                "columns": [],
                "rows": [],
                "truncated": False
            }

        column_names = [
            description[0] for description in cursor.description
        ]

        rows = cursor.fetchmany(51)
        truncated = len(rows) > 50
        rows = rows[:50]

        return {
            "columns": column_names,
            "rows": rows,
            "truncated": truncated
        }

    finally:
        conn.set_progress_handler(None, 0)