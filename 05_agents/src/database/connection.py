import sqlite3

def get_connection(path: str = "../data/original/Chinook.sqlite") -> sqlite3.Connection:
    try:
        conn = sqlite3.connect(path)
        return conn
    except sqlite3.Error:
        raise