import sqlite3
from models.schema import ColumnSchema, ForeignKeySchema, TableSchema

def read_schema(conn: sqlite3.Connection) -> list[str]:
    table_names = []
    cursor = conn.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%';")
    tables = cursor.fetchall()

    for table in tables:
        table_name = table[0]
        table_names.append(table_name)

    return table_names


def extract_column_metadata(conn: sqlite3.Connection, table_name: str) -> list[ColumnSchema]:
    cursor = conn.execute(f"PRAGMA table_info({table_name});")
    columns = cursor.fetchall()
    column_schemas = []

    for column in columns:
        column_schema = ColumnSchema(
            name = column[1],
            data_type = column[2],
            is_nullable = not bool(column[3]),
            is_primary_key = bool(column[5]),
        )
        column_schemas.append(column_schema)

    return column_schemas


def extract_foreign_key_metadata(conn: sqlite3.Connection, table_name: str) -> list[ForeignKeySchema]:
    cursor = conn.execute(f"PRAGMA foreign_key_list({table_name});")
    foreign_keys = cursor.fetchall()
    foreign_key_metadata = []

    for fk in foreign_keys:
        foreign_key = ForeignKeySchema(
            table=fk[2],
            from_column=fk[3],
            to_column=fk[4],
            on_update=fk[5],
            on_delete=fk[6],
        )
        foreign_key_metadata.append(foreign_key)

    return foreign_key_metadata


def get_database_schema(conn: sqlite3.Connection) -> list[TableSchema]:
    table_names = read_schema(conn)
    tables = []

    for table_name in table_names:
        column_metadata = extract_column_metadata(conn, table_name)
        foreign_key_metadata = extract_foreign_key_metadata(conn, table_name)

        table_schema = TableSchema(
            name=table_name,
            columns=column_metadata,
            foreign_keys=foreign_key_metadata
        )

        tables.append(table_schema)

    return tables


def get_sample_rows(conn: sqlite3.Connection, table_name: str, limit: int = 3) -> list[dict]:
    if not isinstance(table_name, str) or table_name not in read_schema(conn):
        raise ValueError(f"Unknown table name: {table_name!r}")
    if type(limit) is not int or limit <= 0:
        raise ValueError("limit must be a positive integer")

    quoted_table_name = '"' + table_name.replace('"', '""') + '"'
    cursor = conn.execute(f"SELECT * FROM {quoted_table_name} LIMIT ?;", (limit,))
    column_names = [column[0] for column in cursor.description]
    rows = cursor.fetchall()
    return [dict(zip(column_names, row)) for row in rows]


def describe_table(conn: sqlite3.Connection, table_name: str) -> TableSchema:
    if not isinstance(table_name, str) or table_name not in read_schema(conn):
        raise ValueError(f"Unknown table name: {table_name!r}")

    column_metadata = extract_column_metadata(conn, table_name)
    foreign_key_metadata = extract_foreign_key_metadata(conn, table_name)
    sample_rows = get_sample_rows(conn, table_name)

    return TableSchema(
        name=table_name,
        columns=column_metadata,
        foreign_keys=foreign_key_metadata,
        sample_rows=sample_rows
    )