# Step 1.2: Database Metrics & Data Quality Validation

## Overview
This step implements comprehensive validation of the embeddings database to ensure data quality before visualization.

## Files Created/Modified

### `/home/leif/know-sys/visual/test_visualization.py`
Complete rewrite of the test file with the `DatabaseMetricsValidator` class that performs:

## Key Features

### 1. **DatabaseMetricsValidator Class**
Core validation utility with the following methods:

#### Database Connection & Basic Metrics
- `connect()` - Establish PostgreSQL connection with pgvector support
- `close()` - Clean up connection
- `get_total_rows()` - Count total documents
- `get_vector_dimensions()` - Get vector dimensionality
- `get_table_size()` - Get total table size on disk
- `get_index_size()` - Get HNSW index size

#### Data Quality Checks
- `get_null_embeddings_count()` - Count NULL embedding vectors
- `get_null_content_count()` - Count NULL/empty content
- `validate_vector_consistency()` - Validate all vectors have expected dimensions (samples 100 vectors)
- `validate_vector_values()` - Check for NaN, Inf, or unreasonable magnitudes (samples 100 vectors)
- `get_content_length_stats()` - Gather content length statistics
- `generate_report()` - Comprehensive validation report with all checks

### 2. **Pytest Tests**
Eight validation tests that verify:
- ✓ Database connectivity
- ✓ Vector dimensionality matches expected (1536 for text-embedding-3-small)
- ✓ No NULL embeddings
- ✓ No NULL content
- ✓ Vector consistency across dataset
- ✓ Vector values are valid (no NaN/Inf)
- ✓ Content exists and is reasonable
- ✓ Comprehensive report generation with detailed output

## How to Run

### Run All Tests
```bash
pytest visual/test_visualization.py -v
```

### Run Specific Test
```bash
pytest visual/test_visualization.py::test_generate_report -v -s
```

### Run Specific Category
```bash
# All connection/metrics tests
pytest visual/test_visualization.py::test_db_connection -v

# All quality tests
pytest visual/test_visualization.py::test_vector_consistency -v
pytest visual/test_visualization.py::test_vector_values -v
```

## Output Example

The `test_generate_report()` test produces formatted output:

```
======================================================================
DATABASE QUALITY VALIDATION REPORT
======================================================================

--- Metadata ---
  total_rows..................... 5000
  table_size................... 15 MB
  index_size................... 8 MB

--- Vector Dimensions ---
  Expected.......................... 1536
  Actual............................ 1536
  Valid............................. True

--- Data Quality ---
  Total Rows........................ 5000
  NULL Embeddings................... 0
  NULL Content...................... 0
  Valid Rows........................ 5000

--- Vector Consistency Check (Sample: 100) ---
  Valid............................. True
  Inconsistent Count................ 0

--- Vector Values Check (Sample: 100) ---
  Valid............................. True
  Issue Count....................... 0

--- Content Statistics ---
  Min Length........................ 45
  Max Length..................... 8234
  Avg Length..................... 1205.3
  Unique Content................. 4998

--- Overall Status ---
  VALID............................. True
======================================================================
```

## Decision Gate (Phase A)

Based on total row count:
- **< 10,000 rows:** ✓ GO - Sigma.js handles easily
- **10k-100k rows:** ⚠ CAUTION - Need WebGL optimization
- **> 100k rows:** ✗ NO-GO (directly) - Need server-side sampling/tiling

## Edge Cases Handled

1. **Memory Overload**: Uses sampling (100 vectors) instead of full dataset
2. **NULL Values**: Detects and reports NULL embeddings/content
3. **Dimensionality Mismatch**: Validates against expected 1536 dims
4. **Invalid Values**: Checks for NaN, Inf, unusual magnitudes
5. **Empty Content**: Reports empty or NULL content issues
6. **Database Errors**: Clear error messages and exception handling

## Configuration

Uses settings from `rag/config.py`:
- `DATABASE_CONFIG` - PostgreSQL connection parameters
- `EMBEDDING_DIMENSIONS` - Expected vector dimensionality (1536)
- `TABLE_NAME` - "documents" table
- `EMBEDDING_COL` - "embedding" vector column

## Next Steps

After passing Step 1.2 validation:
→ Proceed to **Step 2: Dimensionality Reduction** (UMAP implementation)
