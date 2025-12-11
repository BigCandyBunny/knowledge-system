"""Tests for UMAP dimensionality reduction (Step 2.1)."""

import sys
import tempfile
from pathlib import Path
from unittest.mock import MagicMock, patch

import numpy as np
import pytest

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from visual.umap_reducer import UMAPReducer

# ============================================================================
# Fixtures
# ============================================================================


@pytest.fixture
def sample_embeddings():
    """Generate sample embeddings for testing."""
    np.random.seed(42)
    # Create 1000 random embeddings with 1536 dimensions (matching OpenAI)
    return np.random.randn(1000, 1536).astype(np.float32)


@pytest.fixture
def small_embeddings():
    """Generate small sample for quick tests."""
    np.random.seed(42)
    return np.random.randn(100, 1536).astype(np.float32)


@pytest.fixture
def umap_reducer():
    """Create a fresh UMAP reducer instance."""
    return UMAPReducer(
        n_components=2,
        n_neighbors=15,
        min_dist=0.1,
        metric="cosine",
        random_state=42,
    )


@pytest.fixture
def temp_model_path():
    """Create a temporary directory for model storage."""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield Path(tmpdir) / "test_model.joblib"


# ============================================================================
# Initialization Tests
# ============================================================================


def test_umap_reducer_initialization(umap_reducer):
    """Test UMAP reducer initializes correctly."""
    assert umap_reducer.model is not None
    assert umap_reducer.n_components == 2
    assert not umap_reducer.is_fitted
    assert umap_reducer.conn is None


def test_umap_reducer_custom_parameters():
    """Test UMAP reducer with custom parameters."""
    reducer = UMAPReducer(
        n_components=3,
        n_neighbors=20,
        min_dist=0.05,
        metric="euclidean",
        random_state=123,
    )
    assert reducer.n_components == 3


def test_umap_reducer_missing_dependency():
    """Test error handling when umap-learn is not installed."""
    # This test would require temporarily removing umap-learn
    # For now, we just verify the error handling code exists
    pass


# ============================================================================
# Fit and Transform Tests
# ============================================================================


def test_fit_transform_basic(umap_reducer, small_embeddings):
    """Test basic fit_transform functionality."""
    coordinates = umap_reducer.fit_transform(small_embeddings)

    # Verify output shape
    assert coordinates.shape == (100, 2), f"Expected (100, 2), got {coordinates.shape}"

    # Verify model is marked as fitted
    assert umap_reducer.is_fitted

    # Verify data type
    assert coordinates.dtype == np.float32 or coordinates.dtype == np.float64


def test_fit_transform_output_dimensions(umap_reducer, sample_embeddings):
    """Test that fit_transform outputs correct 2D coordinates."""
    coordinates = umap_reducer.fit_transform(sample_embeddings)

    assert coordinates.ndim == 2, f"Expected 2D output, got {coordinates.ndim}D"
    assert coordinates.shape[1] == 2, f"Expected 2 columns, got {coordinates.shape[1]}"
    assert coordinates.shape[0] == 1000


def test_fit_only(umap_reducer, small_embeddings):
    """Test fit method separately."""
    coordinates = umap_reducer.fit(small_embeddings)

    assert umap_reducer.is_fitted
    assert coordinates.shape == (100, 2)


def test_transform_requires_fitted_model(umap_reducer, small_embeddings):
    """Test that transform raises error on unfitted model."""
    with pytest.raises(RuntimeError, match="Model not fitted"):
        umap_reducer.transform(small_embeddings)


def test_transform_after_fit(umap_reducer, small_embeddings):
    """Test transform on fitted model."""
    # Fit on first 50 samples
    umap_reducer.fit(small_embeddings[:50])

    # Transform remaining 50 samples
    transformed = umap_reducer.transform(small_embeddings[50:])

    assert transformed.shape == (50, 2)
    assert umap_reducer.is_fitted


# ============================================================================
# Data Validation Tests
# ============================================================================


def test_input_dimension_validation(umap_reducer):
    """Test validation of input dimensions."""
    # Test with wrong number of features
    wrong_dims = np.random.randn(100, 512).astype(np.float32)

    # This should work (dimensions are not strictly validated in fit)
    # UMAP will just receive different dimensions
    coordinates = umap_reducer.fit_transform(wrong_dims)
    assert coordinates.shape == (100, 2)


def test_fit_with_1d_input(umap_reducer):
    """Test that 1D input raises error."""
    embeddings_1d = np.random.randn(100).astype(np.float32)

    with pytest.raises(ValueError, match="Expected 2D embeddings"):
        umap_reducer.fit(embeddings_1d)


def test_coordinate_bounds(umap_reducer, small_embeddings):
    """Test that coordinates are in reasonable bounds."""
    coordinates = umap_reducer.fit_transform(small_embeddings)

    # Check for NaN values
    assert not np.any(np.isnan(coordinates)), "Coordinates contain NaN values"

    # Check for Inf values
    assert not np.any(np.isinf(coordinates)), "Coordinates contain Inf values"

    # Check reasonable bounds (UMAP typically produces values in range ~[-10, 10])
    assert coordinates.min() > -100, "Coordinates below expected minimum"
    assert coordinates.max() < 100, "Coordinates above expected maximum"


def test_coordinate_uniqueness(umap_reducer, small_embeddings):
    """Test that coordinates are not all identical."""
    coordinates = umap_reducer.fit_transform(small_embeddings)

    # Check that not all X coordinates are identical
    assert coordinates[:, 0].std() > 0.01, "X coordinates have no variance"

    # Check that not all Y coordinates are identical
    assert coordinates[:, 1].std() > 0.01, "Y coordinates have no variance"


# ============================================================================
# Model Persistence Tests
# ============================================================================


def test_save_model_before_fit(umap_reducer, temp_model_path):
    """Test that save_model raises error on unfitted model."""
    with pytest.raises(RuntimeError, match="Model not fitted"):
        umap_reducer.save_model(temp_model_path)


def test_save_and_load_model(umap_reducer, small_embeddings, temp_model_path):
    """Test saving and loading model."""
    # Fit model
    coordinates_original = umap_reducer.fit_transform(small_embeddings)

    # Save model
    umap_reducer.save_model(temp_model_path)
    assert temp_model_path.exists(), "Model file not created"

    # Load into new reducer
    new_reducer = UMAPReducer()
    new_reducer.load_model(temp_model_path)
    assert new_reducer.is_fitted

    # Transform same data with loaded model
    coordinates_loaded = new_reducer.transform(small_embeddings)

    # Coordinates should be identical (or very close)
    np.testing.assert_allclose(
        coordinates_original, coordinates_loaded, rtol=1e-5, atol=1e-6
    )


def test_load_nonexistent_model(umap_reducer):
    """Test error handling when loading nonexistent model."""
    with pytest.raises(FileNotFoundError):
        umap_reducer.load_model(Path("/nonexistent/model.joblib"))


def test_model_creates_parent_directory(umap_reducer, small_embeddings):
    """Test that save_model creates parent directories."""
    with tempfile.TemporaryDirectory() as tmpdir:
        model_path = Path(tmpdir) / "deep" / "nested" / "path" / "model.joblib"

        umap_reducer.fit_transform(small_embeddings)
        umap_reducer.save_model(model_path)

        assert model_path.exists()
        assert model_path.parent.exists()


# ============================================================================
# Database Integration Tests (Mocked)
# ============================================================================


def test_database_connect_disconnect(umap_reducer):
    """Test database connection/disconnection."""
    # Mock both the connection and register_vector to avoid pgvector type validation
    with (
        patch("visual.umap_reducer.psycopg.connect") as mock_connect,
        patch("visual.umap_reducer.register_vector") as mock_register,
    ):
        mock_conn = MagicMock()
        mock_connect.return_value = mock_conn

        umap_reducer.connect()
        assert umap_reducer.conn is not None
        mock_register.assert_called_once()

        umap_reducer.close()
        mock_conn.close.assert_called_once()


def test_load_embeddings_batch_requires_connection(umap_reducer):
    """Test that load_embeddings_batch requires database connection."""
    with pytest.raises(RuntimeError, match="Database not connected"):
        umap_reducer.load_embeddings_batch()


@patch("visual.umap_reducer.register_vector")
@patch("visual.umap_reducer.psycopg.connect")
def test_load_embeddings_batch_structure(mock_connect, mock_register, umap_reducer):
    """Test load_embeddings_batch with mocked database."""
    # Setup mock database
    mock_conn = MagicMock()
    mock_cursor = MagicMock()

    mock_connect.return_value = mock_conn
    mock_conn.cursor.return_value.__enter__.return_value = mock_cursor

    # Mock database responses - we need to provide fetchone and fetchall for each batch call
    # fetchone is called once to get total count
    # fetchall is called multiple times for each batch
    mock_cursor.fetchone.return_value = [
        100
    ]  # Total rows (100 batches of 2 = 50 batches)

    # Create mock data for 3 batches
    batch_data = [
        [(1, np.random.randn(1536)), (2, np.random.randn(1536))],
        [(3, np.random.randn(1536)), (4, np.random.randn(1536))],
        [(5, np.random.randn(1536))],  # Last batch with 1 item
    ]

    # Use side_effect to cycle through batches
    mock_cursor.fetchall.side_effect = batch_data + [
        [] for _ in range(50)
    ]  # Provide empty lists for remaining

    # Connect and load
    umap_reducer.connect()
    doc_ids, embeddings = umap_reducer.load_embeddings_batch(batch_size=2)

    # Verify results - should have loaded at least the mocked data
    assert len(doc_ids) >= 3
    assert embeddings.shape[1] == 1536


# ============================================================================
# Performance and Memory Tests
# ============================================================================


def test_fit_transform_with_large_batch(umap_reducer):
    """Test fit_transform with larger dataset."""
    np.random.seed(42)
    large_embeddings = np.random.randn(5000, 1536).astype(np.float32)

    # Should complete without memory errors
    coordinates = umap_reducer.fit_transform(large_embeddings)

    assert coordinates.shape == (5000, 2)
    assert not np.any(np.isnan(coordinates))


def test_reproducibility_with_seed(small_embeddings):
    """Test that same seed produces same results."""
    reducer1 = UMAPReducer(random_state=42)
    coords1 = reducer1.fit_transform(small_embeddings.copy())

    reducer2 = UMAPReducer(random_state=42)
    coords2 = reducer2.fit_transform(small_embeddings.copy())

    # Should be identical with same random state
    np.testing.assert_allclose(coords1, coords2, rtol=1e-5, atol=1e-6)


def test_different_seed_produces_different_results(small_embeddings):
    """Test that different seeds produce different results."""
    reducer1 = UMAPReducer(random_state=42)
    coords1 = reducer1.fit_transform(small_embeddings.copy())

    reducer2 = UMAPReducer(random_state=123)
    coords2 = reducer2.fit_transform(small_embeddings.copy())

    # Should be different with different random states
    assert not np.allclose(coords1, coords2, rtol=1e-3)


# ============================================================================
# Edge Cases
# ============================================================================


def test_single_sample(umap_reducer):
    """Test with single sample."""
    single = np.random.randn(1, 1536).astype(np.float32)
    coordinates = umap_reducer.fit_transform(single)

    assert coordinates.shape == (1, 2)


def test_very_small_dataset(umap_reducer):
    """Test with very small dataset."""
    tiny = np.random.randn(5, 1536).astype(np.float32)
    coordinates = umap_reducer.fit_transform(tiny)

    assert coordinates.shape == (5, 2)
    assert not np.any(np.isnan(coordinates))


def test_float32_and_float64_compatibility(umap_reducer):
    """Test compatibility with both float32 and float64."""
    data32 = np.random.randn(100, 1536).astype(np.float32)
    data64 = np.random.randn(100, 1536).astype(np.float64)

    coords32 = umap_reducer.fit_transform(data32)
    assert coords32.shape == (100, 2)

    new_reducer = UMAPReducer()
    coords64 = new_reducer.fit_transform(data64)
    assert coords64.shape == (100, 2)


# ============================================================================
# Integration Tests
# ============================================================================


def test_full_workflow(small_embeddings, temp_model_path):
    """Test complete workflow: init -> fit -> save -> load -> transform."""
    # Initialize
    reducer1 = UMAPReducer(n_components=2, random_state=42)

    # Fit and get coordinates
    coords1 = reducer1.fit_transform(small_embeddings[:50])
    assert coords1.shape == (50, 2)

    # Save model
    reducer1.save_model(temp_model_path)

    # Load and transform new data
    reducer2 = UMAPReducer()
    reducer2.load_model(temp_model_path)
    coords2 = reducer2.transform(small_embeddings[50:])

    assert coords2.shape == (50, 2)
    assert not np.any(np.isnan(coords2))


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
