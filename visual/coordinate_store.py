"""Coordinate storage utilities for visualization.

This module provides utilities to save and load 2D UMAP coordinates
to/from the PostgreSQL database.
"""

import sys
from collections.abc import Iterator
from datetime import datetime
from pathlib import Path

import numpy as np
import psycopg

# Add parent directory to path so we can import rag module
sys.path.insert(0, str(Path(__file__).parent.parent))

from visual.db_schema import get_connection


class CoordinateStore:
    """Handle saving and loading of 2D coordinates to/from database."""

    def __init__(self, conn: psycopg.Connection | None = None):
        """Initialize coordinate store.

        Args:
            conn: Optional database connection. If None, creates a new one.
        """
        self._owns_connection = conn is None
        self.conn = conn if conn else get_connection()

    def close(self) -> None:
        """Close database connection if we own it."""
        if self._owns_connection and self.conn:
            self.conn.close()

    def __enter__(self):
        """Context manager entry."""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.close()

    def save_coordinates(
        self,
        doc_ids: list[int],
        coords: np.ndarray,
        batch_size: int = 1000,
    ) -> int:
        """Save coordinates to database.

        Args:
            doc_ids: List of document IDs.
            coords: NumPy array of shape (n_samples, 2) with x, y coordinates.
            batch_size: Number of updates per transaction (default: 1000).

        Returns:
            Number of documents updated.

        Raises:
            ValueError: If doc_ids and coords have mismatched lengths.
            ValueError: If coords is not 2D or doesn't have 2 columns.
        """
        if len(doc_ids) != len(coords):
            raise ValueError(
                f"Mismatched lengths: {len(doc_ids)} doc_ids vs {len(coords)} coordinates"
            )

        if coords.ndim != 2 or coords.shape[1] != 2:
            raise ValueError(f"Expected coordinates shape (n, 2), got {coords.shape}")

        # Validate coordinate bounds (reject NaN/Inf)
        if np.any(np.isnan(coords)) or np.any(np.isinf(coords)):
            raise ValueError("Coordinates contain NaN or Inf values")

        timestamp = datetime.now()
        updated = 0

        with self.conn.cursor() as cur:
            # Process in batches for better performance
            for i in range(0, len(doc_ids), batch_size):
                batch_ids = doc_ids[i : i + batch_size]
                batch_coords = coords[i : i + batch_size]

                # Use executemany for batch updates
                cur.executemany(
                    """
                    UPDATE documents 
                    SET x_coord = %s, y_coord = %s, computed_at = %s
                    WHERE id = %s
                    """,
                    [
                        (float(x), float(y), timestamp, doc_id)
                        for doc_id, (x, y) in zip(batch_ids, batch_coords)
                    ],
                )
                updated += len(batch_ids)

            self.conn.commit()

        return updated

    def load_coordinates(
        self,
        only_with_coords: bool = True,
    ) -> tuple[list[int], np.ndarray]:
        """Load coordinates from database.

        Args:
            only_with_coords: If True, only load documents with coordinates.
                             If False, load all documents (missing coordinates
                             are represented as NaN values).

        Returns:
            Tuple of (document_ids, coordinates_array).
            - document_ids: List of document IDs.
            - coordinates_array: NumPy array of shape (n_samples, 2).
              When only_with_coords=False, documents without coordinates
              will have NaN values that can be detected with np.isnan().

        Raises:
            ValueError: If no documents with coordinates found.
        """
        doc_ids = []
        coords = []

        with self.conn.cursor() as cur:
            if only_with_coords:
                cur.execute(
                    """
                    SELECT id, x_coord, y_coord FROM documents
                    WHERE x_coord IS NOT NULL AND y_coord IS NOT NULL
                    ORDER BY id
                    """
                )
            else:
                cur.execute(
                    """
                    SELECT id, x_coord, y_coord FROM documents
                    ORDER BY id
                    """
                )

            for row in cur.fetchall():
                doc_id, x, y = row
                doc_ids.append(doc_id)
                coords.append(
                    [x if x is not None else np.nan, y if y is not None else np.nan]
                )

        if only_with_coords and not doc_ids:
            raise ValueError("No documents with coordinates found")

        return doc_ids, np.array(coords, dtype=np.float32)

    def get_documents_without_coords(self) -> list[int]:
        """Get IDs of documents that don't have coordinates.

        Returns:
            List of document IDs without coordinates.
        """
        with self.conn.cursor() as cur:
            cur.execute(
                """
                SELECT id FROM documents
                WHERE x_coord IS NULL OR y_coord IS NULL
                ORDER BY id
                """
            )
            return [row[0] for row in cur.fetchall()]

    def get_documents_with_coords(self) -> list[int]:
        """Get IDs of documents that have coordinates.

        Returns:
            List of document IDs with coordinates.
        """
        with self.conn.cursor() as cur:
            cur.execute(
                """
                SELECT id FROM documents
                WHERE x_coord IS NOT NULL AND y_coord IS NOT NULL
                ORDER BY id
                """
            )
            return [row[0] for row in cur.fetchall()]

    def clear_coordinates(self) -> int:
        """Clear all coordinates from database.

        Returns:
            Number of documents affected.
        """
        with self.conn.cursor() as cur:
            cur.execute(
                """
                UPDATE documents 
                SET x_coord = NULL, y_coord = NULL, computed_at = NULL
                WHERE x_coord IS NOT NULL OR y_coord IS NOT NULL
                """
            )
            affected = cur.rowcount
            self.conn.commit()
            return affected

    def get_coordinate_stats(self) -> dict:
        """Get statistics about stored coordinates.

        Returns:
            Dictionary with coordinate statistics.
        """
        with self.conn.cursor() as cur:
            cur.execute(
                """
                SELECT 
                    COUNT(*) as total,
                    COUNT(x_coord) as with_coords,
                    MIN(x_coord) as x_min,
                    MAX(x_coord) as x_max,
                    AVG(x_coord) as x_mean,
                    MIN(y_coord) as y_min,
                    MAX(y_coord) as y_max,
                    AVG(y_coord) as y_mean,
                    MIN(computed_at) as first_computed,
                    MAX(computed_at) as last_computed
                FROM documents
                """
            )
            row = cur.fetchone()

            return {
                "total_documents": row[0],
                "documents_with_coords": row[1],
                "documents_without_coords": row[0] - row[1],
                "x_range": (row[2], row[3]) if row[2] is not None else None,
                "x_mean": row[4],
                "y_range": (row[5], row[6]) if row[5] is not None else None,
                "y_mean": row[7],
                "first_computed": row[8],
                "last_computed": row[9],
            }

    def iter_coordinates(
        self,
        batch_size: int = 1000,
    ) -> Iterator[tuple[list[int], np.ndarray]]:
        """Iterate over coordinates in batches.

        Args:
            batch_size: Number of coordinates per batch.

        Yields:
            Tuples of (doc_ids, coordinates) for each batch.
        """
        offset = 0

        while True:
            with self.conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT id, x_coord, y_coord FROM documents
                    WHERE x_coord IS NOT NULL AND y_coord IS NOT NULL
                    ORDER BY id
                    LIMIT %s OFFSET %s
                    """,
                    (batch_size, offset),
                )
                rows = cur.fetchall()

                if not rows:
                    break

                doc_ids = [row[0] for row in rows]
                coords = np.array(
                    [[row[1], row[2]] for row in rows],
                    dtype=np.float32,
                )

                yield doc_ids, coords
                offset += batch_size
