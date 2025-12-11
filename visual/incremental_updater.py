"""Incremental update utilities for visualization coordinates.

This module provides utilities to update coordinates for new documents
using a pre-fitted UMAP model, without needing to refit on all data.
"""

import sys
from pathlib import Path

import numpy as np
import psycopg
from pgvector.psycopg import register_vector
from tqdm import tqdm

# Add parent directory to path so we can import rag module
sys.path.insert(0, str(Path(__file__).parent.parent))

from rag.config import EMBEDDING_DIMENSIONS
from visual.coordinate_store import CoordinateStore
from visual.db_schema import get_connection
from visual.edge_calculator import EdgeCalculator
from visual.umap_reducer import UMAPReducer

# Default model path
DEFAULT_MODEL_PATH = Path(__file__).parent / "models" / "umap_model.joblib"


class IncrementalUpdater:
    """Handle incremental updates for new documents."""

    def __init__(
        self,
        model_path: Path | str = DEFAULT_MODEL_PATH,
        conn: psycopg.Connection | None = None,
    ):
        """Initialize incremental updater.

        Args:
            model_path: Path to saved UMAP model file.
            conn: Optional database connection. If None, creates a new one.

        Raises:
            FileNotFoundError: If model file doesn't exist.
        """
        self.model_path = Path(model_path)
        if not self.model_path.exists():
            raise FileNotFoundError(f"UMAP model not found: {self.model_path}")

        self._owns_connection = conn is None
        self.conn = conn if conn else get_connection()

        # Load UMAP model
        self.reducer = UMAPReducer()
        self.reducer.load_model(self.model_path)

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

    def find_new_documents(self) -> list[int]:
        """Find documents without coordinates.

        Returns:
            List of document IDs that don't have coordinates yet.
        """
        with self.conn.cursor() as cur:
            cur.execute(
                """
                SELECT id FROM documents
                WHERE embedding IS NOT NULL 
                  AND (x_coord IS NULL OR y_coord IS NULL)
                ORDER BY id
                """
            )
            return [row[0] for row in cur.fetchall()]

    def load_embeddings_for_docs(
        self,
        doc_ids: list[int],
        batch_size: int = 1000,
    ) -> np.ndarray:
        """Load embeddings for specific document IDs.

        Args:
            doc_ids: List of document IDs.
            batch_size: Batch size for loading.

        Returns:
            NumPy array of shape (n_samples, embedding_dim).
        """
        embeddings = []

        with self.conn.cursor() as cur:
            for i in range(0, len(doc_ids), batch_size):
                batch_ids = doc_ids[i : i + batch_size]

                cur.execute(
                    """
                    SELECT id, embedding FROM documents
                    WHERE id = ANY(%s)
                    ORDER BY id
                    """,
                    (batch_ids,),
                )

                for doc_id, embedding in cur.fetchall():
                    if hasattr(embedding, "to_numpy"):
                        embeddings.append(embedding.to_numpy())
                    else:
                        embeddings.append(np.array(embedding, dtype=np.float32))

        return np.array(embeddings, dtype=np.float32)

    def transform_new_embeddings(
        self,
        doc_ids: list[int] | None = None,
    ) -> tuple[list[int], np.ndarray]:
        """Transform embeddings for new documents using fitted model.

        Args:
            doc_ids: Optional list of document IDs. If None, finds new documents.

        Returns:
            Tuple of (document_ids, coordinates_array).

        Raises:
            ValueError: If no new documents to process.
        """
        if doc_ids is None:
            doc_ids = self.find_new_documents()

        if not doc_ids:
            raise ValueError("No new documents to process")

        # Load embeddings
        embeddings = self.load_embeddings_for_docs(doc_ids)

        # Validate dimensions
        if embeddings.shape[1] != EMBEDDING_DIMENSIONS:
            raise ValueError(
                f"Expected {EMBEDDING_DIMENSIONS} dimensions, got {embeddings.shape[1]}"
            )

        # Transform using fitted model
        coordinates = self.reducer.transform(embeddings)

        return doc_ids, coordinates

    def update_edges_for_documents(
        self,
        doc_ids: list[int],
        k: int = 5,
        show_progress: bool = True,
    ) -> int:
        """Update edges for specific documents.

        Deletes old edges involving these documents and computes new ones.

        Args:
            doc_ids: List of document IDs to update edges for.
            k: Number of nearest neighbors per document.
            show_progress: Whether to show progress bar.

        Returns:
            Number of edges created.
        """
        edge_calc = EdgeCalculator(conn=self.conn)

        # Clear old edges for these documents
        edge_calc.clear_edges(doc_ids)

        # Compute new edges
        edges = edge_calc.compute_knn_edges(
            k=k, doc_ids=doc_ids, show_progress=show_progress
        )

        # Save edges
        return edge_calc.save_edges(edges)

    def run_incremental_update(
        self,
        compute_edges: bool = True,
        k_neighbors: int = 5,
        show_progress: bool = True,
    ) -> dict:
        """Run full incremental update for new documents.

        Args:
            compute_edges: Whether to compute edges for new documents.
            k_neighbors: Number of neighbors for edge computation.
            show_progress: Whether to show progress.

        Returns:
            Dictionary with update results.
        """
        results = {
            "new_documents_found": 0,
            "coordinates_computed": 0,
            "edges_computed": 0,
            "errors": [],
        }

        try:
            # Find new documents
            new_docs = self.find_new_documents()
            results["new_documents_found"] = len(new_docs)

            if not new_docs:
                return results

            # Transform embeddings
            if show_progress:
                print(f"Transforming {len(new_docs)} new documents...")

            doc_ids, coordinates = self.transform_new_embeddings(new_docs)

            # Save coordinates
            coord_store = CoordinateStore(conn=self.conn)
            saved = coord_store.save_coordinates(doc_ids, coordinates)
            results["coordinates_computed"] = saved

            # Compute edges if requested
            if compute_edges:
                if show_progress:
                    print(f"Computing edges for {len(new_docs)} documents...")

                edges_created = self.update_edges_for_documents(
                    doc_ids, k=k_neighbors, show_progress=show_progress
                )
                results["edges_computed"] = edges_created

        except Exception as e:
            results["errors"].append(str(e))

        return results


def check_model_exists(model_path: Path = DEFAULT_MODEL_PATH) -> bool:
    """Check if UMAP model exists.

    Args:
        model_path: Path to model file.

    Returns:
        True if model exists, False otherwise.
    """
    return model_path.exists()
