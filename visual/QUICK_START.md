# Quick Start: UMAP Coordinate Computation

## 🚀 Get Started in 30 Seconds

### 1. Basic Execution
```bash
cd /home/leif/know-sys
uv run python visual/compute_umap_coordinates.py
```

**Output**:
- ✅ Console output with progress and statistics
- ✅ `visual/coordinates.npy` - NumPy array (29,176 × 2)

### 2. Save Model for Step 2.3
```bash
uv run python visual/compute_umap_coordinates.py --save-model
```

**Output**:
- ✅ `visual/coordinates.npy` - Coordinates
- ✅ `visual/models/umap_model.joblib` - Fitted model

### 3. Custom Output Paths
```bash
uv run python visual/compute_umap_coordinates.py \
    --save-model \
    --output-path visual/my_coords.npy \
    --model-path visual/models/custom_model.joblib
```

## 🧪 Run Tests

```bash
# All tests (26 tests, ~50 seconds)
uv run pytest visual/test_umap_reducer.py -v

# Specific test
uv run pytest visual/test_umap_reducer.py::test_fit_transform_basic -v

# With coverage
uv run pytest visual/test_umap_reducer.py --cov=visual.umap_reducer
```

## 📚 Core Classes

### UMAPReducer
```python
from visual.umap_reducer import UMAPReducer

# Initialize
reducer = UMAPReducer(
    n_components=2,
    n_neighbors=15,
    min_dist=0.1,
    metric='cosine',
    random_state=42
)

# Load data from database
reducer.connect()
doc_ids, embeddings = reducer.load_embeddings_batch(batch_size=1000)

# Fit and compute coordinates
coordinates = reducer.fit_transform(embeddings)

# Save model for later
reducer.save_model(Path('visual/models/umap_model.joblib'))
reducer.close()
```

## 📊 Output Format

### Coordinates Array
```python
import numpy as np

coords = np.load('visual/coordinates.npy')
print(coords.shape)  # (29176, 2)
print(coords[0])     # [x_coord, y_coord]
```

## 🔍 Configuration

All defaults are optimized for the 29,176 document dataset:

| Parameter | Default | Notes |
|-----------|---------|-------|
| n_components | 2 | Output dimensions (X, Y) |
| n_neighbors | 15 | Good for 29k documents |
| min_dist | 0.1 | Maintains global structure |
| metric | 'cosine' | Matches pgvector similarity |
| batch_size | 1000 | Memory efficient loading |
| random_state | 42 | Reproducibility |

## ⚡ Performance

- **Computation Time**: ~50 seconds (with database)
- **Memory Usage**: ~178 MB embeddings + overhead
- **Test Suite**: ~50 seconds (26 tests)

## 🐛 Troubleshooting

### Issue: "Database connection failed"
```
Solution: Check DATABASE_CONFIG in rag/config.py
```

### Issue: "Out of memory"
```
Solution: Reduce batch_size
uv run python visual/compute_umap_coordinates.py --batch-size 500
```

### Issue: "UMAP import error"
```
Solution: Install dependencies
uv pip install umap-learn>=0.5.5 joblib>=1.3.0
```

## 📋 Next Steps

1. **Run basic computation**:
   ```bash
   uv run python visual/compute_umap_coordinates.py
   ```

2. **Verify coordinates**:
   ```bash
   python3 -c "import numpy as np; coords = np.load('visual/coordinates.npy'); print(f'Shape: {coords.shape}, Range: [{coords.min():.2f}, {coords.max():.2f}]')"
   ```

3. **Save model for incremental updates**:
   ```bash
   uv run python visual/compute_umap_coordinates.py --save-model
   ```

4. **Proceed to Step 2.2**: Save coordinates to database

## 📖 Full Documentation

See `visual/STEP_2_1_README.md` for comprehensive documentation.

---

**Step 2.1 Status**: ✅ Complete
**Test Status**: ✅ 26/26 Passing
