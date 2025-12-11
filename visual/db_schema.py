"""Database schema migration utilities for visualization coordinates.

This module provides utilities to extend the PostgreSQL database schema
with coordinate columns for storing 2D UMAP projections.
"""

import sys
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


def column_exists(conn: psycopg.Connection, table: str, column: str) -> bool:
    """Check if a column exists in a table.

    Args:
        conn: Database connection.
        table: Table name.
        column: Column name.

    Returns:
        True if column exists, False otherwise.
    """
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT EXISTS (
                SELECT 1 FROM information_schema.columns 
                WHERE table_name = %s AND column_name = %s
            )
            """,
            (table, column),
        )
        return cur.fetchone()[0]


def add_coordinate_columns(conn: psycopg.Connection | None = None) -> dict[str, bool]:
    """Add x_coord, y_coord, and computed_at columns to documents table.

    Args:
        conn: Optional database connection. If None, creates a new one.

    Returns:
        Dictionary with column names and whether they were added.
    """
    close_conn = False
    if conn is None:
        conn = get_connection()
        close_conn = True

    results = {}
    columns_to_add = [
        ("x_coord", "FLOAT"),
        ("y_coord", "FLOAT"),
        ("computed_at", "TIMESTAMP"),
    ]

    try:
        with conn.cursor() as cur:
            for col_name, col_type in columns_to_add:
                if column_exists(conn, "documents", col_name):
                    results[col_name] = False  # Already exists
                else:
                    cur.execute(
                        f"ALTER TABLE documents ADD COLUMN {col_name} {col_type};"
                    )
                    results[col_name] = True  # Added

            conn.commit()
    finally:
        if close_conn:
            conn.close()

    return results


def create_edges_table(conn: psycopg.Connection | None = None) -> bool:
    """Create edges table for storing document similarity relationships.

    Args:
        conn: Optional database connection. If None, creates a new one.

    Returns:
        True if table was created, False if it already existed.
    """
    close_conn = False
    if conn is None:
        conn = get_connection()
        close_conn = True

    try:
        with conn.cursor() as cur:
            # Check if table exists
            cur.execute(
                """
                SELECT EXISTS (
                    SELECT 1 FROM information_schema.tables 
                    WHERE table_name = 'edges'
                )
                """
            )
            if cur.fetchone()[0]:
                return False  # Table already exists

            # Create edges table
            cur.execute(
                """
                CREATE TABLE edges (
                    id SERIAL PRIMARY KEY,
                    source_id INTEGER REFERENCES documents(id) ON DELETE CASCADE,
                    target_id INTEGER REFERENCES documents(id) ON DELETE CASCADE,
                    similarity_score FLOAT NOT NULL,
                    created_at TIMESTAMP DEFAULT NOW(),
                    UNIQUE(source_id, target_id)
                )
                """
            )

            # Create indexes for efficient lookups
            cur.execute("CREATE INDEX idx_edges_source ON edges(source_id)")
            cur.execute("CREATE INDEX idx_edges_target ON edges(target_id)")
            cur.execute("CREATE INDEX idx_edges_similarity ON edges(similarity_score)")

            conn.commit()
            return True
    finally:
        if close_conn:
            conn.close()


def get_schema_status(conn: psycopg.Connection | None = None) -> dict:
    """Get current schema status for visualization features.

    Args:
        conn: Optional database connection. If None, creates a new one.

    Returns:
        Dictionary with schema status information.
    """
    close_conn = False
    if conn is None:
        conn = get_connection()
        close_conn = True

    try:
        status = {
            "coordinate_columns": {
                "x_coord": column_exists(conn, "documents", "x_coord"),
                "y_coord": column_exists(conn, "documents", "y_coord"),
                "computed_at": column_exists(conn, "documents", "computed_at"),
            },
            "edges_table": False,
            "documents_with_coords": 0,
            "total_documents": 0,
            "total_edges": 0,
        }

        with conn.cursor() as cur:
            # Check if edges table exists
            cur.execute(
                """
                SELECT EXISTS (
                    SELECT 1 FROM information_schema.tables 
                    WHERE table_name = 'edges'
                )
                """
            )
            status["edges_table"] = cur.fetchone()[0]

            # Count documents
            cur.execute("SELECT COUNT(*) FROM documents")
            status["total_documents"] = cur.fetchone()[0]

            # Count documents with coordinates
            if status["coordinate_columns"]["x_coord"]:
                cur.execute("SELECT COUNT(*) FROM documents WHERE x_coord IS NOT NULL")
                status["documents_with_coords"] = cur.fetchone()[0]

            # Count edges
            if status["edges_table"]:
                cur.execute("SELECT COUNT(*) FROM edges")
                status["total_edges"] = cur.fetchone()[0]

        return status
    finally:
        if close_conn:
            conn.close()


def run_migrations() -> dict:
    """Run all schema migrations.

    Returns:
        Dictionary with migration results.
    """
    conn = get_connection()
    try:
        results = {
            "coordinate_columns": add_coordinate_columns(conn),
            "edges_table": create_edges_table(conn),
        }
        return results
    finally:
        conn.close()


if __name__ == "__main__":
    print("Running schema migrations...")
    print("=" * 50)

    # Show current status
    print("\nCurrent schema status:")
    status = get_schema_status()
    for key, value in status.items():
        print(f"  {key}: {value}")

    # Run migrations
    print("\nRunning migrations...")
    results = run_migrations()

    print("\nMigration results:")
    for key, value in results.items():
        print(f"  {key}: {value}")

    # Show final status
    print("\nFinal schema status:")
    status = get_schema_status()
    for key, value in status.items():
        print(f"  {key}: {value}")

    print("\n✓ Migrations complete!")
