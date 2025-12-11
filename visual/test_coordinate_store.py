"""Tests for coordinate storage and edge calculation (Phase 3).

This module contains tests for:
- Schema migrations
- Coordinate save/load operations
- Edge calculation
- Incremental update workflow
"""

import sys
import tempfile
from datetime import datetime
from pathlib import Path
from unittest.mock import MagicMock, patch

import numpy as np
import pytest

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))


# ============================================================================
# Fixtures
# ============================================================================


@pytest.fixture
def sample_coordinates():
    """Generate sample 2D coordinates."""
    np.random.seed(42)
    return np.random.randn(100, 2).astype(np.float32)


@pytest.fixture
def sample_doc_ids():
    """Generate sample document IDs."""
    return list(range(1, 101))


@pytest.fixture
def mock_connection():
    """Create a mock database connection."""
    conn = MagicMock()
    cursor = MagicMock()
    conn.cursor.return_value.__enter__.return_value = cursor
    conn.cursor.return_value.__exit__ = MagicMock(return_value=False)
    return conn, cursor


# ============================================================================
# Schema Migration Tests
# ============================================================================


class TestDbSchema:
    """Tests for db_schema module."""

    def test_column_exists_returns_true(self, mock_connection):
        """Test column_exists returns True when column exists."""
        from visual.db_schema import column_exists

        conn, cursor = mock_connection
        cursor.fetchone.return_value = [True]

        result = column_exists(conn, "documents", "x_coord")

        assert result is True
        cursor.execute.assert_called_once()

    def test_column_exists_returns_false(self, mock_connection):
        """Test column_exists returns False when column doesn't exist."""
        from visual.db_schema import column_exists

        conn, cursor = mock_connection
        cursor.fetchone.return_value = [False]

        result = column_exists(conn, "documents", "nonexistent")

        assert result is False

    @patch("visual.db_schema.get_connection")
    @patch("visual.db_schema.column_exists")
    def test_add_coordinate_columns_skips_existing(
        self, mock_exists, mock_get_conn, mock_connection
    ):
        """Test add_coordinate_columns skips existing columns."""
        from visual.db_schema import add_coordinate_columns

        conn, cursor = mock_connection
        mock_get_conn.return_value = conn
        mock_exists.return_value = True  # All columns exist

        results = add_coordinate_columns()

        assert results["x_coord"] is False
        assert results["y_coord"] is False
        assert results["computed_at"] is False

    @patch("visual.db_schema.get_connection")
    @patch("visual.db_schema.column_exists")
    def test_add_coordinate_columns_adds_new(
        self, mock_exists, mock_get_conn, mock_connection
    ):
        """Test add_coordinate_columns adds new columns."""
        from visual.db_schema import add_coordinate_columns

        conn, cursor = mock_connection
        mock_get_conn.return_value = conn
        mock_exists.return_value = False  # No columns exist

        results = add_coordinate_columns()

        assert results["x_coord"] is True
        assert results["y_coord"] is True
        assert results["computed_at"] is True
        assert cursor.execute.call_count == 3  # Three ALTER TABLE calls

    @patch("visual.db_schema.get_connection")
    def test_create_edges_table_skips_existing(self, mock_get_conn, mock_connection):
        """Test create_edges_table skips if table exists."""
        from visual.db_schema import create_edges_table

        conn, cursor = mock_connection
        mock_get_conn.return_value = conn
        cursor.fetchone.return_value = [True]  # Table exists

        result = create_edges_table()

        assert result is False

    @patch("visual.db_schema.get_connection")
    def test_create_edges_table_creates_new(self, mock_get_conn, mock_connection):
        """Test create_edges_table creates new table."""
        from visual.db_schema import create_edges_table

        conn, cursor = mock_connection
        mock_get_conn.return_value = conn
        cursor.fetchone.return_value = [False]  # Table doesn't exist

        result = create_edges_table()

        assert result is True
        # Should have CREATE TABLE + 3 CREATE INDEX calls
        assert cursor.execute.call_count >= 4


# ============================================================================
# Coordinate Store Tests
# ============================================================================


class TestCoordinateStore:
    """Tests for CoordinateStore class."""

    def test_save_coordinates_validates_lengths(self, mock_connection):
        """Test save_coordinates validates doc_ids and coords lengths."""
        from visual.coordinate_store import CoordinateStore

        conn, cursor = mock_connection
        store = CoordinateStore(conn=conn)

        doc_ids = [1, 2, 3]
        coords = np.array([[1.0, 2.0], [3.0, 4.0]])  # Only 2 rows

        with pytest.raises(ValueError, match="Mismatched lengths"):
            store.save_coordinates(doc_ids, coords)

    def test_save_coordinates_validates_shape(self, mock_connection):
        """Test save_coordinates validates coordinate shape."""
        from visual.coordinate_store import CoordinateStore

        conn, cursor = mock_connection
        store = CoordinateStore(conn=conn)

        doc_ids = [1, 2, 3]
        coords = np.array([[1.0, 2.0, 3.0], [4.0, 5.0, 6.0], [7.0, 8.0, 9.0]])  # 3 cols

        with pytest.raises(ValueError, match="Expected coordinates shape"):
            store.save_coordinates(doc_ids, coords)

    def test_save_coordinates_rejects_nan(self, mock_connection):
        """Test save_coordinates rejects NaN values."""
        from visual.coordinate_store import CoordinateStore

        conn, cursor = mock_connection
        store = CoordinateStore(conn=conn)

        doc_ids = [1, 2, 3]
        coords = np.array([[1.0, 2.0], [np.nan, 4.0], [5.0, 6.0]])

        with pytest.raises(ValueError, match="NaN or Inf"):
            store.save_coordinates(doc_ids, coords)

    def test_save_coordinates_rejects_inf(self, mock_connection):
        """Test save_coordinates rejects Inf values."""
        from visual.coordinate_store import CoordinateStore

        conn, cursor = mock_connection
        store = CoordinateStore(conn=conn)

        doc_ids = [1, 2, 3]
        coords = np.array([[1.0, 2.0], [np.inf, 4.0], [5.0, 6.0]])

        with pytest.raises(ValueError, match="NaN or Inf"):
            store.save_coordinates(doc_ids, coords)

    def test_save_coordinates_success(
        self, mock_connection, sample_doc_ids, sample_coordinates
    ):
        """Test save_coordinates successfully saves data."""
        from visual.coordinate_store import CoordinateStore

        conn, cursor = mock_connection
        store = CoordinateStore(conn=conn)

        result = store.save_coordinates(sample_doc_ids, sample_coordinates)

        assert result == 100
        cursor.executemany.assert_called()
        conn.commit.assert_called_once()

    def test_load_coordinates_only_with_coords(self, mock_connection):
        """Test load_coordinates with only_with_coords=True."""
        from visual.coordinate_store import CoordinateStore

        conn, cursor = mock_connection
        cursor.fetchall.return_value = [
            (1, 1.0, 2.0),
            (2, 3.0, 4.0),
        ]

        store = CoordinateStore(conn=conn)
        doc_ids, coords = store.load_coordinates(only_with_coords=True)

        assert doc_ids == [1, 2]
        assert coords.shape == (2, 2)
        np.testing.assert_array_equal(coords, [[1.0, 2.0], [3.0, 4.0]])

    def test_load_coordinates_raises_on_empty(self, mock_connection):
        """Test load_coordinates raises error when no documents found."""
        from visual.coordinate_store import CoordinateStore

        conn, cursor = mock_connection
        cursor.fetchall.return_value = []

        store = CoordinateStore(conn=conn)

        with pytest.raises(ValueError, match="No documents with coordinates"):
            store.load_coordinates(only_with_coords=True)

    def test_load_coordinates_returns_nan_for_missing(self, mock_connection):
        """Test load_coordinates returns NaN for documents without coordinates."""
        from visual.coordinate_store import CoordinateStore

        conn, cursor = mock_connection
        cursor.fetchall.return_value = [
            (1, 1.0, 2.0),
            (2, None, None),  # Missing coordinates
            (3, 3.0, None),  # Partially missing
        ]

        store = CoordinateStore(conn=conn)
        doc_ids, coords = store.load_coordinates(only_with_coords=False)

        assert doc_ids == [1, 2, 3]
        assert coords.shape == (3, 2)
        # First doc has valid coordinates
        np.testing.assert_array_equal(coords[0], [1.0, 2.0])
        # Second doc has NaN for both
        assert np.isnan(coords[1, 0])
        assert np.isnan(coords[1, 1])
        # Third doc has NaN for y only
        assert coords[2, 0] == 3.0
        assert np.isnan(coords[2, 1])

    def test_get_documents_without_coords(self, mock_connection):
        """Test get_documents_without_coords returns correct IDs."""
        from visual.coordinate_store import CoordinateStore

        conn, cursor = mock_connection
        cursor.fetchall.return_value = [(1,), (5,), (10,)]

        store = CoordinateStore(conn=conn)
        result = store.get_documents_without_coords()

        assert result == [1, 5, 10]

    def test_clear_coordinates(self, mock_connection):
        """Test clear_coordinates clears all coordinates."""
        from visual.coordinate_store import CoordinateStore

        conn, cursor = mock_connection
        cursor.rowcount = 50

        store = CoordinateStore(conn=conn)
        result = store.clear_coordinates()

        assert result == 50
        conn.commit.assert_called_once()

    def test_context_manager(self, mock_connection):
        """Test CoordinateStore as context manager."""
        from visual.coordinate_store import CoordinateStore

        conn, cursor = mock_connection

        with CoordinateStore(conn=conn) as store:
            assert store.conn is conn

        # Should not close since we passed the connection
        conn.close.assert_not_called()


# ============================================================================
# Edge Calculator Tests
# ============================================================================


class TestEdgeCalculator:
    """Tests for EdgeCalculator class."""

    def test_compute_knn_edges_basic(self, mock_connection):
        """Test compute_knn_edges basic functionality."""
        from visual.edge_calculator import EdgeCalculator

        conn, cursor = mock_connection
        # Mock: first call returns doc IDs, subsequent calls return neighbors
        cursor.fetchall.side_effect = [
            [(1,), (2,)],  # Document IDs
            [(2, 0.95)],  # Neighbors for doc 1
            [(1, 0.95)],  # Neighbors for doc 2
        ]

        calc = EdgeCalculator(conn=conn)
        edges = calc.compute_knn_edges(k=1, show_progress=False)

        assert len(edges) == 2
        assert edges[0] == (1, 2, 0.95)
        assert edges[1] == (2, 1, 0.95)

    def test_save_edges_basic(self, mock_connection):
        """Test save_edges saves edges to database."""
        from visual.edge_calculator import EdgeCalculator

        conn, cursor = mock_connection
        edges = [
            (1, 2, 0.9),
            (1, 3, 0.8),
            (2, 3, 0.7),
        ]

        calc = EdgeCalculator(conn=conn)
        result = calc.save_edges(edges)

        assert result == 3
        cursor.executemany.assert_called_once()
        conn.commit.assert_called_once()

    def test_save_edges_with_replace(self, mock_connection):
        """Test save_edges with replace_existing=True."""
        from visual.edge_calculator import EdgeCalculator

        conn, cursor = mock_connection
        cursor.rowcount = 10
        edges = [(1, 2, 0.9)]

        calc = EdgeCalculator(conn=conn)
        calc.save_edges(edges, replace_existing=True)

        # Should have DELETE call before INSERT
        calls = cursor.execute.call_args_list
        assert any("DELETE" in str(call) for call in calls)

    def test_clear_edges_all(self, mock_connection):
        """Test clear_edges clears all edges."""
        from visual.edge_calculator import EdgeCalculator

        conn, cursor = mock_connection
        cursor.rowcount = 100

        calc = EdgeCalculator(conn=conn)
        result = calc.clear_edges()

        assert result == 100

    def test_clear_edges_specific_docs(self, mock_connection):
        """Test clear_edges clears edges for specific documents."""
        from visual.edge_calculator import EdgeCalculator

        conn, cursor = mock_connection
        cursor.rowcount = 10

        calc = EdgeCalculator(conn=conn)
        result = calc.clear_edges(doc_ids=[1, 2, 3])

        assert result == 10
        # Should use ANY in query
        calls = cursor.execute.call_args_list
        assert any("ANY" in str(call) for call in calls)

    def test_get_neighbors(self, mock_connection):
        """Test get_neighbors returns neighbors sorted by similarity."""
        from visual.edge_calculator import EdgeCalculator

        conn, cursor = mock_connection
        cursor.fetchall.return_value = [
            (2, 0.95),
            (3, 0.85),
            (4, 0.75),
        ]

        calc = EdgeCalculator(conn=conn)
        neighbors = calc.get_neighbors(doc_id=1)

        assert len(neighbors) == 3
        assert neighbors[0] == (2, 0.95)
        assert neighbors[1] == (3, 0.85)
        assert neighbors[2] == (4, 0.75)

    def test_get_edge_stats(self, mock_connection):
        """Test get_edge_stats returns statistics."""
        from visual.edge_calculator import EdgeCalculator

        conn, cursor = mock_connection
        cursor.fetchone.return_value = (
            1000,  # total_edges
            100,  # unique_sources
            100,  # unique_targets
            0.5,  # min_similarity
            0.99,  # max_similarity
            0.8,  # avg_similarity
            datetime.now(),  # first_created
            datetime.now(),  # last_created
        )

        calc = EdgeCalculator(conn=conn)
        stats = calc.get_edge_stats()

        assert stats["total_edges"] == 1000
        assert stats["unique_sources"] == 100
        assert stats["similarity_range"] == (0.5, 0.99)
        assert stats["avg_similarity"] == 0.8


# ============================================================================
# Incremental Updater Tests
# ============================================================================


class TestIncrementalUpdater:
    """Tests for IncrementalUpdater class."""

    def test_init_raises_without_model(self):
        """Test __init__ raises if model file doesn't exist."""
        from visual.incremental_updater import IncrementalUpdater

        with pytest.raises(FileNotFoundError):
            IncrementalUpdater(model_path=Path("/nonexistent/model.joblib"))

    @patch("visual.incremental_updater.UMAPReducer")
    @patch("visual.incremental_updater.get_connection")
    def test_find_new_documents(self, mock_get_conn, mock_reducer, mock_connection):
        """Test find_new_documents returns documents without coordinates."""
        from visual.incremental_updater import IncrementalUpdater

        conn, cursor = mock_connection
        mock_get_conn.return_value = conn
        cursor.fetchall.return_value = [(5,), (10,), (15,)]

        # Create temp model file
        with tempfile.NamedTemporaryFile(suffix=".joblib") as f:
            updater = IncrementalUpdater(model_path=Path(f.name), conn=conn)
            result = updater.find_new_documents()

        assert result == [5, 10, 15]

    @patch("visual.incremental_updater.UMAPReducer")
    @patch("visual.incremental_updater.get_connection")
    def test_transform_new_embeddings_raises_on_empty(
        self, mock_get_conn, mock_reducer, mock_connection
    ):
        """Test transform_new_embeddings raises when no new documents."""
        from visual.incremental_updater import IncrementalUpdater

        conn, cursor = mock_connection
        mock_get_conn.return_value = conn
        cursor.fetchall.return_value = []  # No new documents

        with tempfile.NamedTemporaryFile(suffix=".joblib") as f:
            updater = IncrementalUpdater(model_path=Path(f.name), conn=conn)

            with pytest.raises(ValueError, match="No new documents"):
                updater.transform_new_embeddings()

    def test_check_model_exists(self):
        """Test check_model_exists function."""
        from visual.incremental_updater import check_model_exists

        # Non-existent path
        assert check_model_exists(Path("/nonexistent/model.joblib")) is False

        # Existing path
        with tempfile.NamedTemporaryFile(suffix=".joblib") as f:
            assert check_model_exists(Path(f.name)) is True


# ============================================================================
# Integration Tests (Mocked)
# ============================================================================


class TestIntegration:
    """Integration tests using mocked database."""

    @patch("visual.db_schema.get_connection")
    @patch("visual.db_schema.column_exists")
    def test_full_migration_workflow(self, mock_exists, mock_get_conn, mock_connection):
        """Test running all migrations."""
        from visual.db_schema import run_migrations

        conn, cursor = mock_connection
        mock_get_conn.return_value = conn
        mock_exists.return_value = False  # Nothing exists
        cursor.fetchone.return_value = [False]  # Edges table doesn't exist

        results = run_migrations()

        assert results["coordinate_columns"]["x_coord"] is True
        assert results["coordinate_columns"]["y_coord"] is True
        assert results["coordinate_columns"]["computed_at"] is True
        assert results["edges_table"] is True

    def test_coordinate_round_trip(self, mock_connection):
        """Test saving and loading coordinates."""
        from visual.coordinate_store import CoordinateStore

        conn, cursor = mock_connection

        # Setup mock responses
        original_coords = np.array(
            [[1.0, 2.0], [3.0, 4.0], [5.0, 6.0]], dtype=np.float32
        )
        doc_ids = [1, 2, 3]

        cursor.fetchall.return_value = [
            (1, 1.0, 2.0),
            (2, 3.0, 4.0),
            (3, 5.0, 6.0),
        ]

        store = CoordinateStore(conn=conn)

        # Save coordinates
        saved = store.save_coordinates(doc_ids, original_coords)
        assert saved == 3

        # Load coordinates
        loaded_ids, loaded_coords = store.load_coordinates()

        assert loaded_ids == doc_ids
        np.testing.assert_array_equal(loaded_coords, original_coords)

    def test_edge_computation_workflow(self, mock_connection):
        """Test computing and saving edges workflow."""
        from visual.edge_calculator import EdgeCalculator

        conn, cursor = mock_connection

        # Mock document IDs
        cursor.fetchall.side_effect = [
            [(1,), (2,), (3,)],  # Document IDs
            [(2, 0.9), (3, 0.8)],  # Neighbors for doc 1
            [(1, 0.9), (3, 0.7)],  # Neighbors for doc 2
            [(1, 0.8), (2, 0.7)],  # Neighbors for doc 3
        ]

        calc = EdgeCalculator(conn=conn)
        result = calc.compute_and_save_edges(k=2, show_progress=False)

        assert result["edges_computed"] == 6  # 3 docs * 2 neighbors each
        assert result["k"] == 2


# ============================================================================
# Edge Cases
# ============================================================================


class TestEdgeCases:
    """Test edge cases and error handling."""

    def test_empty_coordinates(self, mock_connection):
        """Test handling empty coordinate arrays."""
        from visual.coordinate_store import CoordinateStore

        conn, cursor = mock_connection
        store = CoordinateStore(conn=conn)

        doc_ids = []
        coords = np.array([]).reshape(0, 2)

        result = store.save_coordinates(doc_ids, coords)
        assert result == 0

    def test_single_document(self, mock_connection):
        """Test handling single document."""
        from visual.coordinate_store import CoordinateStore

        conn, cursor = mock_connection
        store = CoordinateStore(conn=conn)

        doc_ids = [1]
        coords = np.array([[1.0, 2.0]], dtype=np.float32)

        result = store.save_coordinates(doc_ids, coords)
        assert result == 1

    def test_large_batch(self, mock_connection):
        """Test handling large batches."""
        from visual.coordinate_store import CoordinateStore

        conn, cursor = mock_connection
        store = CoordinateStore(conn=conn)

        # 10000 documents
        doc_ids = list(range(1, 10001))
        coords = np.random.randn(10000, 2).astype(np.float32)

        result = store.save_coordinates(doc_ids, coords, batch_size=1000)
        assert result == 10000
        # Should have called executemany 10 times (10000/1000)
        assert cursor.executemany.call_count == 10


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
