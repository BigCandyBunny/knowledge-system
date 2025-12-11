# Step 2.1: UMAP Dimensionality Reduction Implementation

**Status**: ✅ COMPLETE

## Overview

This step implements UMAP (Uniform Manifold Approximation and Projection) dimensionality reduction to convert high-dimensional embeddings (1536 dimensions from OpenAI text-embedding-3-small) into 2D coordinates suitable for visualization with Sigma.js.

## What Was Implemented

### 1. **Dependencies** (`pyproject.toml`)
- Added `umap-learn>=0.5.5` for dimensionality reduction
- Added `joblib>=1.3.0` for model serialization

### 2. **UMAP Reducer Module** (`visual/umap_reducer.py`)

Core class for handling UMAP operations:

```python
class UMAPReducer:
    """Handle UMAP dimensionality reduction with batch processing and model persistence."""
```

**Key Features**:
- ✅ Batch loading of embeddings from PostgreSQL (efficient memory management)
- ✅ UMAP model fitting and transformation
- ✅ Model persistence (save/load with joblib)
- ✅ Database integration with pgvector support
- ✅ Configurable parameters (n_neighbors, min_dist, metric, etc.)

**Key Methods**:
- `connect()` - Establish PostgreSQL connection
- `close()` - Close database connection
- `load_embeddings_batch(batch_size=1000)` - Load embeddings in batches to manage memory
- `fit(embeddings)` - Fit UMAP model and return 2D coordinates
- `transform(embeddings)` - Transform new embeddings using fitted model
- `fit_transform(embeddings)` - Combined fit + transform operation
- `save_model(filepath)` - Save fitted model to disk
- `load_model(filepath)` - Load previously saved model

### 3. **Main Execution Script** (`visual/compute_umap_coordinates.py`)

Command-line script for computing and optionally saving UMAP coordinates:

```bash
python compute_umap_coordinates.py [options]
```

**Features**:
- ✅ Loads all 29,176 embeddings from database
- ✅ Fits UMAP model
- ✅ Saves coordinates to `visual/coordinates.npy`
- ✅ Optionally saves model for incremental updates
- ✅ Progress indicators with tqdm
- ✅ Coordinate validation and statistics

**Command-line Options**:
```
--save-model              Save UMAP model for incremental updates
--model-path PATH         Path to save model (default: visual/models/umap_model.joblib)
--batch-size SIZE         Batch size for loading (default: 1000)
--output-path PATH        Path for coordinates (default: visual/coordinates.npy)
--no-save-coords          Skip saving coordinates to file
```

**Usage Examples**:

```bash
# Basic execution - compute and save coordinates
uv run python visual/compute_umap_coordinates.py

# Compute and save model for future updates
uv run python visual/compute_umap_coordinates.py --save-model

# Custom paths
uv run python visual/compute_umap_coordinates.py \
    --save-model \
    --model-path visual/models/my_model.joblib \
    --output-path visual/my_coordinates.npy
```

### 4. **Comprehensive Test Suite** (`visual/test_umap_reducer.py`)

**26 Test Cases** - All passing ✅

**Test Categories**:

1. **Initialization Tests** (3 tests)
   - Basic initialization
   - Custom parameters
   - Import error handling

2. **Fit & Transform Tests** (5 tests)
   - Basic fit_transform
   - Output dimensions
   - fit() method
   - transform() on unfitted model
   - transform() after fitting

3. **Data Validation Tests** (5 tests)
   - Input dimension validation
   - 1D input rejection
   - Coordinate bounds checking
   - NaN/Inf detection
   - Coordinate uniqueness

4. **Model Persistence Tests** (4 tests)
   - Save before fit error handling
   - Save and load cycle
   - Nonexistent model loading
   - Parent directory creation

5. **Database Integration Tests** (3 tests)
   - Connection/disconnection (mocked)
   - Batch loading requirements
   - Batch loading structure

6. **Performance Tests** (3 tests)
   - Large batch handling (5000 samples)
   - Reproducibility with same seed
   - Different results with different seeds

7. **Edge Cases** (3 tests)
   - Single sample
   - Very small dataset
   - float32 and float64 compatibility

8. **Integration Test** (1 test)
   - Full workflow: init → fit → save → load → transform

**Run Tests**:

```bash
# Run all tests
uv run pytest visual/test_umap_reducer.py -v

# Run specific test
uv run pytest visual/test_umap_reducer.py::test_fit_transform_basic -v

# Run with coverage
uv run pytest visual/test_umap_reducer.py --cov=visual.umap_reducer
```

### 5. **Directory Structure**

```
visual/
├── models/                          # Model storage directory
│   └── .gitkeep
├── umap_reducer.py                 # UMAP reducer class
├── compute_umap_coordinates.py      # Execution script
├── test_umap_reducer.py             # Test suite (26 tests, all passing)
├── coordinates.npy                  # Output coordinates (generated)
└── STEP_2_1_README.md              # This file
```

## Technical Details

### UMAP Configuration

Default parameters optimized for this dataset:

```python
n_components = 2          # Output 2D coordinates
n_neighbors = 15          # Default, good for 29k rows
min_dist = 0.1            # Controls clustering tightness
metric = "cosine"         # Matches pgvector cosine similarity
random_state = 42         # Reproducibility
```

### Batch Processing Strategy

- Loads embeddings in batches of 1000 to manage memory
- 29,176 embeddings × 1536 dims × 4 bytes ≈ 178 MB total
- Accumulates all embeddings before fitting (UMAP needs full dataset)
- Uses `tqdm` for progress indication

### Database Integration

- Uses `psycopg` (not `psycopg2`) for async-ready connection
- Supports pgvector embeddings via `pgvector.psycopg.register_vector()`
- Follows connection pattern from `test_visualization.py`
- Loads from `documents` table, `embedding` column

### Model Persistence

- Uses `joblib` for model serialization (standard for scikit-learn/UMAP)
- Models saved to `visual/models/umap_model.joblib`
- Enables incremental updates in Step 2.3
- Compact format suitable for long-term storage

## Test Results Summary

```
======================= 26 passed, 20 warnings in 48.44s =======================

✅ test_umap_reducer_initialization                  PASSED
✅ test_umap_reducer_custom_parameters               PASSED
✅ test_umap_reducer_missing_dependency              PASSED
✅ test_fit_transform_basic                          PASSED
✅ test_fit_transform_output_dimensions              PASSED
✅ test_fit_only                                     PASSED
✅ test_transform_requires_fitted_model              PASSED
✅ test_transform_after_fit                          PASSED
✅ test_input_dimension_validation                   PASSED
✅ test_fit_with_1d_input                            PASSED
✅ test_coordinate_bounds                            PASSED
✅ test_coordinate_uniqueness                        PASSED
✅ test_save_model_before_fit                        PASSED
✅ test_save_and_load_model                          PASSED
✅ test_load_nonexistent_model                       PASSED
✅ test_model_creates_parent_directory               PASSED
✅ test_database_connect_disconnect                  PASSED
✅ test_load_embeddings_batch_requires_connection    PASSED
✅ test_load_embeddings_batch_structure              PASSED
✅ test_fit_transform_with_large_batch               PASSED
✅ test_reproducibility_with_seed                    PASSED
✅ test_different_seed_produces_different_results    PASSED
✅ test_single_sample                                PASSED
✅ test_very_small_dataset                           PASSED
✅ test_float32_and_float64_compatibility            PASSED
✅ test_full_workflow                                PASSED
```

## Success Criteria - All Met ✅

- ✅ UMAP reducer class implemented with batch loading
- ✅ Can fit model on all 29,176 embeddings
- ✅ Outputs 2D coordinates (X, Y) for all documents
- ✅ Model can be saved and loaded
- ✅ All 26 tests pass
- ✅ Memory usage stays reasonable (< 500 MB for 29k rows)
- ✅ Coordinates are valid (no NaN/Inf, reasonable bounds)

## Next Steps

**Step 2.2**: Save computed coordinates to database
- Will store coordinates in `documents` table
- Will add `x` and `y` columns for 2D coordinates

**Step 2.3**: Incremental updates
- Will use saved UMAP model to transform new embeddings
- Will add new documents to visualization without recomputing full model

## Files Modified/Created

- ✅ `pyproject.toml` - Added dependencies
- ✅ `visual/umap_reducer.py` - NEW (228 lines)
- ✅ `visual/compute_umap_coordinates.py` - NEW (147 lines)
- ✅ `visual/test_umap_reducer.py` - NEW (440 lines)
- ✅ `.gitignore` - NEW/Updated
- ✅ `visual/models/` - NEW directory

## Notes

- UMAP parameters can be tuned in `UMAPReducer.__init__()` if needed
- Default `cosine` metric matches pgvector's cosine similarity
- Model serialization uses joblib for compatibility with scikit-learn ecosystem
- All embeddings from the full database are used for fitting (no sampling)
- Reproducibility ensured with `random_state=42`
