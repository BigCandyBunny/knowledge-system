"""Tests for database metrics and data quality validation (Step 1.2)."""

import sys
from pathlib import Path

import numpy as np
import psycopg
import pytest
from pgvector.psycopg import register_vector

# Add parent directory to path so we can import rag module
sys.path.insert(0, str(Path(__file__).parent.parent))

from rag.config import DATABASE_CONFIG, EMBEDDING_DIMENSIONS

# Configuration
EXPECTED_VECTOR_DIM = EMBEDDING_DIMENSIONS
TABLE_NAME = "documents"
EMBEDDING_COL = "embedding"


class DatabaseMetricsValidator:
    """Validates embeddings database for visualization readiness."""

    def __init__(self):
        self.conn = None
        self.connect()

    def connect(self):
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

    def close(self):
        """Close database connection."""
        if self.conn:
            self.conn.close()

    def get_total_rows(self) -> int:
        """Get total number of documents in the table."""
        with self.conn.cursor() as cur:
            cur.execute(f"SELECT COUNT(*) FROM {TABLE_NAME};")
            return cur.fetchone()[0]

    def get_vector_dimensions(self) -> int:
        """Get vector dimensionality from first non-null embedding."""
        with self.conn.cursor() as cur:
            cur.execute(
                f"SELECT vector_dims({EMBEDDING_COL}) FROM {TABLE_NAME} "
                f"WHERE {EMBEDDING_COL} IS NOT NULL LIMIT 1;"
            )
            result = cur.fetchone()
            return result[0] if result else None

    def get_null_embeddings_count(self) -> int:
        """Count rows with NULL embeddings."""
        with self.conn.cursor() as cur:
            cur.execute(
                f"SELECT COUNT(*) FROM {TABLE_NAME} WHERE {EMBEDDING_COL} IS NULL;"
            )
            return cur.fetchone()[0]

    def get_null_content_count(self) -> int:
        """Count rows with NULL content."""
        with self.conn.cursor() as cur:
            cur.execute(
                f"SELECT COUNT(*) FROM {TABLE_NAME} WHERE content IS NULL OR content = '';"
            )
            return cur.fetchone()[0]

    def get_table_size(self) -> str:
        """Get total table size including indexes."""
        with self.conn.cursor() as cur:
            cur.execute(
                f"SELECT pg_size_pretty(pg_total_relation_size('{TABLE_NAME}'));"
            )
            return cur.fetchone()[0]

    def get_index_size(self) -> str:
        """Get index size specifically."""
        with self.conn.cursor() as cur:
            cur.execute(f"SELECT pg_size_pretty(pg_indexes_size('{TABLE_NAME}'));")
            return cur.fetchone()[0]

    def validate_vector_consistency(self, sample_size: int = 100) -> dict:
        """
        Validate that all sampled vectors have consistent dimensions.

        Returns:
            dict with validation results
        """
        with self.conn.cursor() as cur:
            cur.execute(
                f"SELECT {EMBEDDING_COL} FROM {TABLE_NAME} "
                f"WHERE {EMBEDDING_COL} IS NOT NULL "
                f"ORDER BY RANDOM() LIMIT %s;",
                (sample_size,),
            )
            vectors = cur.fetchall()

        if not vectors:
            return {
                "valid": False,
                "reason": "No vectors found in database",
                "sample_size": 0,
            }

        inconsistent = []
        for idx, (vec,) in enumerate(vectors):
            if len(vec) != EXPECTED_VECTOR_DIM:
                inconsistent.append(
                    {
                        "index": idx,
                        "actual_dim": len(vec),
                        "expected_dim": EXPECTED_VECTOR_DIM,
                    }
                )

        return {
            "valid": len(inconsistent) == 0,
            "sample_size": len(vectors),
            "expected_dim": EXPECTED_VECTOR_DIM,
            "inconsistent_count": len(inconsistent),
            "inconsistencies": inconsistent[:5],  # First 5 for debugging
        }

    def validate_vector_values(self, sample_size: int = 100) -> dict:
        """
        Validate vector values are numeric and within reasonable bounds.

        Returns:
            dict with validation results
        """
        with self.conn.cursor() as cur:
            cur.execute(
                f"SELECT {EMBEDDING_COL} FROM {TABLE_NAME} "
                f"WHERE {EMBEDDING_COL} IS NOT NULL "
                f"ORDER BY RANDOM() LIMIT %s;",
                (sample_size,),
            )
            vectors = cur.fetchall()

        if not vectors:
            return {
                "valid": False,
                "reason": "No vectors found in database",
            }

        issues = []
        for idx, (vec,) in enumerate(vectors):
            try:
                arr = np.array(vec, dtype=np.float32)

                # Check for NaN or Inf
                if np.any(np.isnan(arr)) or np.any(np.isinf(arr)):
                    issues.append(
                        {
                            "index": idx,
                            "issue": "Contains NaN or Inf values",
                        }
                    )

                # Check magnitude (embeddings should be normalized or reasonable)
                magnitude = np.linalg.norm(arr)
                if magnitude < 0.1 or magnitude > 100:
                    issues.append(
                        {
                            "index": idx,
                            "issue": f"Unusual magnitude: {magnitude:.4f}",
                        }
                    )

            except (ValueError, TypeError) as e:
                issues.append({"index": idx, "issue": f"Type error: {str(e)}"})

        return {
            "valid": len(issues) == 0,
            "sample_size": len(vectors),
            "issue_count": len(issues),
            "issues": issues[:5],  # First 5 for debugging
        }

    def get_content_length_stats(self) -> dict:
        """Get statistics about content length."""
        with self.conn.cursor() as cur:
            cur.execute(
                f"""
                SELECT 
                    MIN(LENGTH(content)) as min_length,
                    MAX(LENGTH(content)) as max_length,
                    AVG(LENGTH(content)) as avg_length,
                    COUNT(DISTINCT content) as unique_count
                FROM {TABLE_NAME}
                WHERE content IS NOT NULL;
                """
            )
            result = cur.fetchone()

        if not result or result[0] is None:
            return {"valid": False, "reason": "No content found"}

        return {
            "min_length": result[0],
            "max_length": result[1],
            "avg_length": round(result[2], 2),
            "unique_content_count": result[3],
        }

    def generate_report(self) -> dict:
        """Generate comprehensive data quality report."""
        total_rows = self.get_total_rows()
        null_embeddings = self.get_null_embeddings_count()
        null_content = self.get_null_content_count()
        dims = self.get_vector_dimensions()
        vector_consistency = self.validate_vector_consistency(sample_size=100)
        vector_values = self.validate_vector_values(sample_size=100)
        content_stats = self.get_content_length_stats()

        # Calculate pass/fail
        all_valid = (
            null_embeddings == 0
            and null_content == 0
            and dims == EXPECTED_VECTOR_DIM
            and vector_consistency["valid"]
            and vector_values["valid"]
        )

        report = {
            "metadata": {
                "total_rows": total_rows,
                "table_size": self.get_table_size(),
                "index_size": self.get_index_size(),
            },
            "vector_dimensions": {
                "expected": EXPECTED_VECTOR_DIM,
                "actual": dims,
                "valid": dims == EXPECTED_VECTOR_DIM,
            },
            "data_quality": {
                "null_embeddings": null_embeddings,
                "null_content": null_content,
                "valid_rows": total_rows - null_embeddings - null_content,
            },
            "vector_consistency": vector_consistency,
            "vector_values": vector_values,
            "content_stats": content_stats,
            "overall_valid": all_valid,
        }

        return report


# ============================================================================
# Pytest Tests
# ============================================================================


@pytest.fixture
def validator():
    """Fixture to create and cleanup validator."""
    val = DatabaseMetricsValidator()
    yield val
    val.close()


def test_db_connection(validator):
    """Test that we can connect to the database."""
    rows = validator.get_total_rows()
    assert rows >= 0, "Should be able to get row count"


def test_vector_dimensions(validator):
    """Test that vectors have expected dimensionality."""
    dims = validator.get_vector_dimensions()
    if dims is not None:
        assert dims == EXPECTED_VECTOR_DIM, (
            f"Expected {EXPECTED_VECTOR_DIM} dims, got {dims}"
        )


def test_no_null_embeddings(validator):
    """Test that there are no NULL embeddings."""
    null_count = validator.get_null_embeddings_count()
    assert null_count == 0, f"Found {null_count} NULL embeddings"


def test_no_null_content(validator):
    """Test that there are no NULL or empty content values."""
    null_count = validator.get_null_content_count()
    assert null_count == 0, f"Found {null_count} NULL/empty content values"


def test_vector_consistency(validator):
    """Test that all vectors have consistent dimensions."""
    result = validator.validate_vector_consistency(sample_size=100)
    assert result["valid"], (
        f"Vector consistency check failed: {result['inconsistencies']}"
    )


def test_vector_values(validator):
    """Test that vector values are valid (no NaN, Inf, etc)."""
    result = validator.validate_vector_values(sample_size=100)
    assert result["valid"], f"Vector value check failed: {result['issues']}"


def test_content_exists(validator):
    """Test that content is present and reasonable."""
    stats = validator.get_content_length_stats()
    assert "min_length" in stats, "Should have content length stats"
    assert stats["min_length"] > 0, "Content should have non-zero length"


# ============================================================================
# Manual Test/Report Generation
# ============================================================================


def test_generate_report(validator):
    """Generate and display full validation report."""
    report = validator.generate_report()

    print("\n" + "=" * 70)
    print("DATABASE QUALITY VALIDATION REPORT")
    print("=" * 70)

    print("\n--- Metadata ---")
    for key, value in report["metadata"].items():
        print(f"  {key:.<30} {value}")

    print("\n--- Vector Dimensions ---")
    dims = report["vector_dimensions"]
    print(f"  Expected{dims['expected']:.<25}")
    print(f"  Actual{dims['actual']:.<27}")
    print(f"  Valid{str(dims['valid']):.<28}")

    print("\n--- Data Quality ---")
    meta = report["metadata"]
    dq = report["data_quality"]
    print(f"  Total Rows{meta['total_rows']:.<20}")
    print(f"  NULL Embeddings{dq['null_embeddings']:.<15}")
    print(f"  NULL Content{dq['null_content']:.<18}")
    print(f"  Valid Rows{dq['valid_rows']:.<20}")

    print("\n--- Vector Consistency Check (Sample: 100) ---")
    vc = report["vector_consistency"]
    print(f"  Valid{str(vc['valid']):.<28}")
    print(f"  Inconsistent Count{vc['inconsistent_count']:.<12}")
    if vc["inconsistencies"]:
        print(f"  Issues (first 5): {vc['inconsistencies']}")

    print("\n--- Vector Values Check (Sample: 100) ---")
    vv = report["vector_values"]
    print(f"  Valid{str(vv['valid']):.<28}")
    print(f"  Issue Count{vv['issue_count']:.<19}")
    if vv["issues"]:
        print(f"  Issues (first 5): {vv['issues']}")

    print("\n--- Content Statistics ---")
    cs = report["content_stats"]
    if "min_length" in cs:
        print(f"  Min Length{cs['min_length']:.<20}")
        print(f"  Max Length{cs['max_length']:.<20}")
        print(f"  Avg Length{cs['avg_length']:.<20}")
        print(f"  Unique Content{cs['unique_content_count']:.<16}")

    print("\n--- Overall Status ---")
    print(f"  VALID{str(report['overall_valid']):.<25}")
    print("=" * 70 + "\n")

    # Assert overall validity
    assert report["overall_valid"], (
        "Database did not pass quality validation - see details above"
    )
