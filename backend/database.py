import os
import sqlite3
from pathlib import Path

# Local development uses SQLite.
# Render production uses PostgreSQL through DATABASE_URL.

DB_PATH = Path(__file__).resolve().parent / "ewaste.db"
DATABASE_URL = os.getenv("DATABASE_URL")


class DatabaseConnection:
    """Provides a common interface for SQLite and PostgreSQL."""

    def __init__(self, connection, is_postgres=False):
        self.connection = connection
        self.is_postgres = is_postgres

    def execute(self, query, parameters=()):
        if self.is_postgres:
            query = query.replace("?", "%s")

        return self.connection.execute(query, parameters)

    def commit(self):
        self.connection.commit()

    def close(self):
        self.connection.close()


def get_connection():
    if DATABASE_URL:
        import psycopg
        from psycopg.rows import dict_row

        database_url = DATABASE_URL

        if database_url.startswith("postgres://"):
            database_url = database_url.replace(
                "postgres://",
                "postgresql://",
                1
            )

        connection = psycopg.connect(
            database_url,
            row_factory=dict_row
        )

        return DatabaseConnection(connection, is_postgres=True)

    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row

    return DatabaseConnection(connection)


def initialize_database():
    connection = get_connection()

    if DATABASE_URL:
        # PostgreSQL tables
        connection.execute("""
            CREATE TABLE IF NOT EXISTS inventory (
                id BIGSERIAL PRIMARY KEY,
                category TEXT UNIQUE NOT NULL,
                quantity INTEGER DEFAULT 0,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        connection.execute("""
            CREATE TABLE IF NOT EXISTS sorting_history (
                id BIGSERIAL PRIMARY KEY,
                category TEXT NOT NULL,
                confidence REAL NOT NULL,
                sorted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

    else:
        # SQLite tables for local development
        connection.execute("""
            CREATE TABLE IF NOT EXISTS inventory (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                category TEXT UNIQUE NOT NULL,
                quantity INTEGER DEFAULT 0,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        connection.execute("""
            CREATE TABLE IF NOT EXISTS sorting_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                category TEXT NOT NULL,
                confidence REAL NOT NULL,
                sorted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

    connection.commit()
    connection.close()


if __name__ == "__main__":
    initialize_database()
    print("Database initialized successfully!")