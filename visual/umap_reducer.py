"""UMAP dimensionality reduction for embedding visualization.

This module provides utilities to reduce high-dimensional embeddings to 2D
coordinates suitable for visualization with Sigma.js.
"""

import sys
from pathlib import Path

import joblib
import numpy as np
import psycopg
from pgvector.psycopg import register_vector
from tqdm import tqdm

# Add parent directory to path so we can import rag module
sys.path.insert(0, str(Path(__file__).parent.parent))

from rag.config import DATABASE_CONFIG, EMBEDDING_DIMENSIONS

# Configuration
TABLE_NAME = "documents"
EMBEDDING_COL = "embedding"
EXPECTED_VECTOR_DIM = EMBEDDING_DIMENSIONS


class UMAPReducer:
    """Handle UMAP dimensionality reduction with batch processing and model persistence."""

    def __init__(
        self,
        n_components: int = 2,
        n_neighbors: int = 15,
        min_dist: float = 0.1,
        metric: str = "cosine",
        random_state: int = 42,
    ):
        """Initialize UMAP reducer.

        Args:
            n_components: Number of dimensions in output (default: 2 for 2D).
            n_neighbors: Number of neighbors in UMAP (default: 15).
            min_dist: Minimum distance between points (default: 0.1).
            metric: Distance metric ('cosine' or 'euclidean', default: 'cosine').
            random_state: Random seed for reproducibility (default: 42).
        """
        # Import UMAP here to avoid import errors if package not installed
        try:
            from umap import UMAP
        except ImportError:
            raise ImportError(
                "umap-learn is required. Install with: pip install umap-learn>=0.5.5"
            )

        self.model = UMAP(
            n_components=n_components,
            n_neighbors=n_neighbors,
            min_dist=min_dist,
            metric=metric,
            random_state=random_state,
        )
        self.n_components = n_components
        self.is_fitted = False
        self.conn = None

    def connect(self) -> None:
        """Establish connection to PostgreSQL database."""
        conn_str = (
            f"host={DATABASE_CONFIG['host']} "
            f"port={DATABASE_CONFIG['port']} "
            f"dbname={DATABASE_CONFIG['database']} "
            f"user={DATABASE_CONFIG['user']} "
            f"password={DATABASE_CONFIG['password']}"
        )
        self.conn = psycopg.connect(conn_str)
        register_vector(self.conn)

    def close(self) -> None:
        """Close database connection."""
        if self.conn:
            self.conn.close()

    def load_embeddings_batch(
        self, batch_size: int = 1000, offset: int = 0
    ) -> tuple[list[int], np.ndarray]:
        """Load embeddings from database in batches.

        Args:
            batch_size: Number of rows to load per batch (default: 1000).
            offset: Row offset to start from (default: 0).

        Returns:
            Tuple of (document_ids, embeddings_array).
            - document_ids: List of document IDs.
            - embeddings_array: NumPy array of shape (n_samples, n_dims).

        Raises:
            RuntimeError: If database connection is not established.
        """
        if not self.conn:
            raise RuntimeError("Database not connected. Call connect() first.")

        document_ids = []
        embeddings_list = []

        with self.conn.cursor() as cur:
            # Get total count
            cur.execute(f"SELECT COUNT(*) FROM {TABLE_NAME};")
            total_rows = cur.fetchone()[0]

            # Load embeddings in batches with progress bar
            for batch_offset in tqdm(
                range(offset, total_rows, batch_size),
                desc="Loading embeddings",
                unit="batch",
            ):
                cur.execute(
                    f"SELECT id, {EMBEDDING_COL} FROM {TABLE_NAME} "
                    f"ORDER BY id LIMIT %s OFFSET %s;",
                    (batch_size, batch_offset),
                )

                for doc_id, embedding in cur.fetchall():
                    document_ids.append(doc_id)
                    # Convert pgvector to list, then to numpy array
                    if hasattr(embedding, "to_numpy"):
                        embeddings_list.append(embedding.to_numpy())
                    else:
                        embeddings_list.append(np.array(embedding, dtype=np.float32))

        embeddings_array = np.array(embeddings_list, dtype=np.float32)

        # Validate dimensions
        if embeddings_array.shape[1] != EXPECTED_VECTOR_DIM:
            raise ValueError(
                f"Expected {EXPECTED_VECTOR_DIM} dimensions, "
                f"got {embeddings_array.shape[1]}"
            )

        return document_ids, embeddings_array

    def fit(self, embeddings: np.ndarray) -> np.ndarray:
        """Fit UMAP model on embeddings.

        Args:
            embeddings: NumPy array of shape (n_samples, n_features).

        Returns:
            2D coordinates array of shape (n_samples, n_components).
        """
        if embeddings.ndim != 2:
            raise ValueError(f"Expected 2D embeddings, got shape {embeddings.shape}")

        coordinates = self.model.fit_transform(embeddings)
        self.is_fitted = True

        return coordinates

    def transform(self, embeddings: np.ndarray) -> np.ndarray:
        """Transform embeddings using fitted model.

        Args:
            embeddings: NumPy array of shape (n_samples, n_features).

        Returns:
            2D coordinates array of shape (n_samples, n_components).

        Raises:
            RuntimeError: If model is not fitted.
        """
        if not self.is_fitted:
            raise RuntimeError("Model not fitted. Call fit() or fit_transform() first.")

        return self.model.transform(embeddings)

    def fit_transform(self, embeddings: np.ndarray) -> np.ndarray:
        """Fit and transform embeddings in one step.

        Args:
            embeddings: NumPy array of shape (n_samples, n_features).

        Returns:
            2D coordinates array of shape (n_samples, n_components).
        """
        return self.fit(embeddings)

    def save_model(self, filepath: Path) -> None:
        """Save fitted UMAP model to disk.

        Args:
            filepath: Path to save model file.

        Raises:
            RuntimeError: If model is not fitted.
        """
        if not self.is_fitted:
            raise RuntimeError("Model not fitted. Call fit() or fit_transform() first.")

        filepath = Path(filepath)
        filepath.parent.mkdir(parents=True, exist_ok=True)

        joblib.dump(self.model, filepath)

    def load_model(self, filepath: Path) -> None:
        """Load previously saved UMAP model from disk.

        Args:
            filepath: Path to model file.

        Raises:
            FileNotFoundError: If model file doesn't exist.
        """
        filepath = Path(filepath)

        if not filepath.exists():
            raise FileNotFoundError(f"Model file not found: {filepath}")

        self.model = joblib.load(filepath)
        self.is_fitted = True
