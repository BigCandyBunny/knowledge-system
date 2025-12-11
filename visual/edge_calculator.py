"""Edge calculation utilities for document similarity graph.

This module provides utilities to compute K-nearest neighbor edges
between documents using their embeddings.
"""

import sys
from datetime import datetime
from pathlib import Path

import psycopg
from pgvector.psycopg import register_vector
from tqdm import tqdm

# Add parent directory to path so we can import rag module
sys.path.insert(0, str(Path(__file__).parent.parent))

from visual.db_schema import get_connection


class EdgeCalculator:
    """Handle K-NN edge computation and storage."""

    def __init__(self, conn: psycopg.Connection | None = None):
        """Initialize edge calculator.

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

    def compute_knn_edges(
        self,
        k: int = 5,
        doc_ids: list[int] | None = None,
        show_progress: bool = True,
    ) -> list[tuple[int, int, float]]:
        """Compute K-nearest neighbor edges for documents.

        Uses pgvector's <=> operator (cosine distance) with HNSW index.
        Cosine similarity = 1 - cosine distance.

        Args:
            k: Number of nearest neighbors per document (default: 5).
            doc_ids: Optional list of document IDs to process. If None,
                    processes all documents.
            show_progress: Whether to show progress bar.

        Returns:
            List of (source_id, target_id, similarity_score) tuples.
        """
        edges = []

        with self.conn.cursor() as cur:
            # Get document IDs to process
            if doc_ids is None:
                cur.execute(
                    "SELECT id FROM documents WHERE embedding IS NOT NULL ORDER BY id"
                )
                doc_ids = [row[0] for row in cur.fetchall()]

            # Iterate over documents and find K nearest neighbors
            iterator = tqdm(doc_ids, desc="Computing edges", disable=not show_progress)

            for doc_id in iterator:
                # Use cosine distance (<=>), convert to similarity
                # Note: We exclude self-match by filtering WHERE id != source_id
                cur.execute(
                    """
                    SELECT id, 1 - (embedding <=> 
                        (SELECT embedding FROM documents WHERE id = %s)
                    ) AS similarity
                    FROM documents
                    WHERE id != %s AND embedding IS NOT NULL
                    ORDER BY embedding <=> (SELECT embedding FROM documents WHERE id = %s)
                    LIMIT %s
                    """,
                    (doc_id, doc_id, doc_id, k),
                )

                for target_id, similarity in cur.fetchall():
                    edges.append((doc_id, target_id, float(similarity)))

        return edges

    def save_edges(
        self,
        edges: list[tuple[int, int, float]],
        batch_size: int = 1000,
        replace_existing: bool = False,
    ) -> int:
        """Save edges to database.

        Args:
            edges: List of (source_id, target_id, similarity_score) tuples.
            batch_size: Number of inserts per transaction (default: 1000).
            replace_existing: If True, delete existing edges first.

        Returns:
            Number of edges inserted.
        """
        if replace_existing:
            self.clear_edges()

        inserted = 0

        with self.conn.cursor() as cur:
            # Process in batches
            for i in range(0, len(edges), batch_size):
                batch = edges[i : i + batch_size]

                # Use INSERT ... ON CONFLICT to handle duplicates
                cur.executemany(
                    """
                    INSERT INTO edges (source_id, target_id, similarity_score)
                    VALUES (%s, %s, %s)
                    ON CONFLICT (source_id, target_id) 
                    DO UPDATE SET similarity_score = EXCLUDED.similarity_score,
                                  created_at = NOW()
                    """,
                    batch,
                )
                inserted += len(batch)

            self.conn.commit()

        return inserted

    def clear_edges(self, doc_ids: list[int] | None = None) -> int:
        """Clear edges from database.

        Args:
            doc_ids: Optional list of document IDs. If provided, only clears
                    edges involving these documents. If None, clears all edges.

        Returns:
            Number of edges deleted.
        """
        with self.conn.cursor() as cur:
            if doc_ids is None:
                cur.execute("DELETE FROM edges")
            else:
                cur.execute(
                    "DELETE FROM edges WHERE source_id = ANY(%s) OR target_id = ANY(%s)",
                    (doc_ids, doc_ids),
                )
            deleted = cur.rowcount
            self.conn.commit()
            return deleted

    def get_edges(
        self,
        doc_ids: list[int] | None = None,
        min_similarity: float | None = None,
    ) -> list[tuple[int, int, float]]:
        """Get edges from database.

        Args:
            doc_ids: Optional list of document IDs. If provided, only returns
                    edges involving these documents.
            min_similarity: Optional minimum similarity threshold.

        Returns:
            List of (source_id, target_id, similarity_score) tuples.
        """
        with self.conn.cursor() as cur:
            query = "SELECT source_id, target_id, similarity_score FROM edges"
            conditions = []
            params = []

            if doc_ids is not None:
                conditions.append("(source_id = ANY(%s) OR target_id = ANY(%s))")
                params.extend([doc_ids, doc_ids])

            if min_similarity is not None:
                conditions.append("similarity_score >= %s")
                params.append(min_similarity)

            if conditions:
                query += " WHERE " + " AND ".join(conditions)

            query += " ORDER BY source_id, similarity_score DESC"

            cur.execute(query, params)
            return [(row[0], row[1], float(row[2])) for row in cur.fetchall()]

    def get_neighbors(
        self,
        doc_id: int,
        k: int | None = None,
    ) -> list[tuple[int, float]]:
        """Get neighbors of a document.

        Args:
            doc_id: Document ID.
            k: Optional limit on number of neighbors.

        Returns:
            List of (neighbor_id, similarity_score) tuples, sorted by similarity.
        """
        with self.conn.cursor() as cur:
            query = """
                SELECT target_id, similarity_score FROM edges
                WHERE source_id = %s
                ORDER BY similarity_score DESC
            """
            params = [doc_id]

            if k is not None:
                query += " LIMIT %s"
                params.append(k)

            cur.execute(query, params)
            return [(row[0], float(row[1])) for row in cur.fetchall()]

    def get_edge_stats(self) -> dict:
        """Get statistics about stored edges.

        Returns:
            Dictionary with edge statistics.
        """
        with self.conn.cursor() as cur:
            cur.execute(
                """
                SELECT 
                    COUNT(*) as total_edges,
                    COUNT(DISTINCT source_id) as unique_sources,
                    COUNT(DISTINCT target_id) as unique_targets,
                    MIN(similarity_score) as min_similarity,
                    MAX(similarity_score) as max_similarity,
                    AVG(similarity_score) as avg_similarity,
                    MIN(created_at) as first_created,
                    MAX(created_at) as last_created
                FROM edges
                """
            )
            row = cur.fetchone()

            return {
                "total_edges": row[0],
                "unique_sources": row[1],
                "unique_targets": row[2],
                "similarity_range": (row[3], row[4]) if row[3] is not None else None,
                "avg_similarity": float(row[5]) if row[5] is not None else None,
                "first_created": row[6],
                "last_created": row[7],
            }

    def compute_and_save_edges(
        self,
        k: int = 5,
        doc_ids: list[int] | None = None,
        replace_existing: bool = True,
        show_progress: bool = True,
    ) -> dict:
        """Compute and save edges in one operation.

        Args:
            k: Number of nearest neighbors per document (default: 5).
            doc_ids: Optional list of document IDs to process.
            replace_existing: If True, delete existing edges first.
            show_progress: Whether to show progress bar.

        Returns:
            Dictionary with operation results.
        """
        edges = self.compute_knn_edges(
            k=k, doc_ids=doc_ids, show_progress=show_progress
        )
        inserted = self.save_edges(
            edges, replace_existing=replace_existing and doc_ids is None
        )

        return {
            "edges_computed": len(edges),
            "edges_saved": inserted,
            "k": k,
            "documents_processed": len(doc_ids) if doc_ids else "all",
        }
