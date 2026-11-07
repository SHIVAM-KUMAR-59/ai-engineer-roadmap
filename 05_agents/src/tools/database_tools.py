import sqlite3
from database.schema_reader import read_schema, describe_table as read_table_description
from models.schema import TableSchema

def list_tables(conn: sqlite3.Connection) -> list[str]:
    table_names = read_schema(conn)
    return table_names


def describe_table(conn: sqlite3.Connection, table_name: str) -> TableSchema:
    return read_table_description(conn, table_name)


def run_sql(conn: sqlite3.Connection, sql: str) -> dict:
    cursor = conn.execute(sql)

    if cursor.description is None:
        return {
            "columns": [],
            "rows": [],
            "truncated": False
        }

    column_names = [description[0] for description in cursor.description]
    rows = cursor.fetchmany(51)

    truncated = len(rows) > 50
    rows = rows[:50]

    return {
        "columns": column_names,
        "rows": rows,
        "truncated": truncated
    }