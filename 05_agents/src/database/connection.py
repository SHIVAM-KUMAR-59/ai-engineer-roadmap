import sqlite3

from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]

def get_connection(
    path: str = "data/original/Chinook.sqlite"
) -> sqlite3.Connection:

    db_path = PROJECT_ROOT / path

    if not db_path.exists():
        raise FileNotFoundError(f"Database not found: {db_path}")

    try:
        conn = sqlite3.connect(
            f"{db_path.as_uri()}?mode=ro",
            uri=True
        )

        conn.execute("PRAGMA query_only = ON")

        return conn

    except sqlite3.Error as e:
        raise ValueError(f"Error connecting to database: {e}")
    