"""Database connection utilities for API."""

import sys
from collections.abc import Generator
from contextlib import contextmanager
from pathlib import Path

import psycopg
from pgvector.psycopg import register_vector

# Add parent directory to path so we can import rag module
sys.path.insert(0, str(Path(__file__).parent.parent))

from rag.config import DATABASE_CONFIG


def get_connection() -> psycopg.Connection:
    """Create a database connection.

    Returns:
        Active database connection.
    """
    conn_str = (
        f"host={DATABASE_CONFIG['host']} "
        f"port={DATABASE_CONFIG['port']} "
        f"dbname={DATABASE_CONFIG['database']} "
        f"user={DATABASE_CONFIG['user']} "
        f"password={DATABASE_CONFIG['password']}"
    )
    conn = psycopg.connect(conn_str)
    register_vector(conn)
    return conn


@contextmanager
def get_db() -> Generator[psycopg.Connection, None, None]:
    """Context manager for database connections.

    Yields:
        Active database connection.
    """
    conn = get_connection()
    try:
        yield conn
    finally:
        conn.close()
