"""Tests for the visualization API endpoints.

These tests use mocked database connections to test API logic
without requiring a running database.

Run tests:
    uv run pytest api/test_api.py -v
"""

from datetime import datetime
from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient

from api.main import app

client = TestClient(app)


# --- Fixtures ---


@pytest.fixture
def mock_db():
    """Create a mock database connection."""
    mock_conn = MagicMock()
    mock_cursor = MagicMock()
    mock_conn.cursor.return_value.__enter__ = MagicMock(return_value=mock_cursor)
    mock_conn.cursor.return_value.__exit__ = MagicMock(return_value=None)
    return mock_conn, mock_cursor


# --- Health Check Tests ---


class TestHealthCheck:
    """Tests for health check endpoint."""

    def test_health_check_success(self, mock_db):
        """Test health check returns healthy status."""
        mock_conn, mock_cursor = mock_db
        mock_cursor.execute = MagicMock()
        mock_cursor.fetchone.return_value = (1,)

        with patch("api.main.get_db") as mock_get_db:
            mock_get_db.return_value.__enter__ = MagicMock(return_value=mock_conn)
            mock_get_db.return_value.__exit__ = MagicMock(return_value=None)

            response = client.get("/api/health")
            assert response.status_code == 200
            assert response.json()["status"] == "healthy"
            assert response.json()["database"] == "connected"


# --- Nodes Endpoint Tests ---


class TestListNodes:
    """Tests for GET /api/nodes endpoint."""

    def test_list_nodes_success(self, mock_db):
        """Test listing nodes returns paginated response."""
        mock_conn, mock_cursor = mock_db

        # Mock fetchone for count, fetchall for nodes
        mock_cursor.fetchone.return_value = (100,)
        mock_cursor.fetchall.return_value = [
            (1, 1.5, 2.5, "Document content 1"),
            (2, 3.5, 4.5, "Document content 2"),
        ]

        with patch("api.main.get_db") as mock_get_db:
            mock_get_db.return_value.__enter__ = MagicMock(return_value=mock_conn)
            mock_get_db.return_value.__exit__ = MagicMock(return_value=None)

            response = client.get("/api/nodes?limit=10&offset=0")
            assert response.status_code == 200

            data = response.json()
            assert data["total"] == 100
            assert data["limit"] == 10
            assert data["offset"] == 0
            assert data["has_more"] is True
            assert len(data["nodes"]) == 2
            assert data["nodes"][0]["id"] == 1
            assert data["nodes"][0]["x"] == 1.5
            assert data["nodes"][0]["y"] == 2.5

    def test_list_nodes_empty(self, mock_db):
        """Test listing nodes when no results."""
        mock_conn, mock_cursor = mock_db
        mock_cursor.fetchone.return_value = (0,)
        mock_cursor.fetchall.return_value = []

        with patch("api.main.get_db") as mock_get_db:
            mock_get_db.return_value.__enter__ = MagicMock(return_value=mock_conn)
            mock_get_db.return_value.__exit__ = MagicMock(return_value=None)

            response = client.get("/api/nodes")
            assert response.status_code == 200
            data = response.json()
            assert data["total"] == 0
            assert data["nodes"] == []
            assert data["has_more"] is False

    def test_list_nodes_pagination_params(self, mock_db):
        """Test pagination parameters are validated."""
        # Invalid limit (too high)
        response = client.get("/api/nodes?limit=100000")
        assert response.status_code == 422  # Validation error

        # Invalid offset (negative)
        response = client.get("/api/nodes?offset=-1")
        assert response.status_code == 422

    def test_list_nodes_truncates_content(self, mock_db):
        """Test that content is truncated to 200 chars."""
        mock_conn, mock_cursor = mock_db
        long_content = "x" * 500

        mock_cursor.fetchone.return_value = (1,)
        mock_cursor.fetchall.return_value = [(1, 1.0, 2.0, long_content)]

        with patch("api.main.get_db") as mock_get_db:
            mock_get_db.return_value.__enter__ = MagicMock(return_value=mock_conn)
            mock_get_db.return_value.__exit__ = MagicMock(return_value=None)

            response = client.get("/api/nodes")
            assert response.status_code == 200
            snippet = response.json()["nodes"][0]["content_snippet"]
            assert len(snippet) == 200
            assert snippet.endswith("...")


# --- Single Node Tests ---


class TestGetNode:
    """Tests for GET /api/nodes/{node_id} endpoint."""

    def test_get_node_success(self, mock_db):
        """Test getting a single node with neighbors."""
        mock_conn, mock_cursor = mock_db

        # First call: get the node
        # Second call: get neighbors
        mock_cursor.fetchone.side_effect = [
            (
                1,
                1.5,
                2.5,
                "Full document content",
                {"title": "Example", "source_url": "http://example.com"},
                datetime.now(),
            ),
            None,  # End of neighbors cursor
        ]
        mock_cursor.fetchall.return_value = [
            (2, 0.95, 2.0, 3.0, "Neighbor 1 content"),
            (3, 0.85, 4.0, 5.0, "Neighbor 2 content"),
        ]

        with patch("api.main.get_db") as mock_get_db:
            mock_get_db.return_value.__enter__ = MagicMock(return_value=mock_conn)
            mock_get_db.return_value.__exit__ = MagicMock(return_value=None)

            response = client.get("/api/nodes/1")
            assert response.status_code == 200

            data = response.json()
            assert data["id"] == 1
            assert data["x"] == 1.5
            assert data["y"] == 2.5
            assert data["content"] == "Full document content"
            # get_node composes the metadata dict into title:|url:|path: parts.
            assert data["source"] == "title:Example|url:http://example.com"
            assert len(data["neighbors"]) == 2
            assert data["neighbors"][0]["id"] == 2
            assert data["neighbors"][0]["similarity"] == 0.95

    def test_get_node_not_found(self, mock_db):
        """Test 404 when node doesn't exist."""
        mock_conn, mock_cursor = mock_db
        mock_cursor.fetchone.return_value = None

        with patch("api.main.get_db") as mock_get_db:
            mock_get_db.return_value.__enter__ = MagicMock(return_value=mock_conn)
            mock_get_db.return_value.__exit__ = MagicMock(return_value=None)

            response = client.get("/api/nodes/99999")
            assert response.status_code == 404
            assert "not found" in response.json()["detail"].lower()

    def test_get_node_no_neighbors(self, mock_db):
        """Test getting a node with k_neighbors=0."""
        mock_conn, mock_cursor = mock_db
        mock_cursor.fetchone.return_value = (1, 1.5, 2.5, "Content", None, None)
        mock_cursor.fetchall.return_value = []

        with patch("api.main.get_db") as mock_get_db:
            mock_get_db.return_value.__enter__ = MagicMock(return_value=mock_conn)
            mock_get_db.return_value.__exit__ = MagicMock(return_value=None)

            response = client.get("/api/nodes/1?k_neighbors=0")
            assert response.status_code == 200
            assert response.json()["neighbors"] == []


# --- Edges Endpoint Tests ---


class TestListEdges:
    """Tests for GET /api/edges endpoint."""

    def test_list_edges_success(self, mock_db):
        """Test listing edges returns paginated response."""
        mock_conn, mock_cursor = mock_db
        mock_cursor.fetchone.return_value = (1000,)
        mock_cursor.fetchall.return_value = [
            (1, 2, 0.95),
            (1, 3, 0.85),
            (1, 4, 0.75),
        ]

        with patch("api.main.get_db") as mock_get_db:
            mock_get_db.return_value.__enter__ = MagicMock(return_value=mock_conn)
            mock_get_db.return_value.__exit__ = MagicMock(return_value=None)

            response = client.get("/api/edges")
            assert response.status_code == 200

            data = response.json()
            assert data["total"] == 1000
            assert len(data["edges"]) == 3
            assert data["edges"][0]["source_id"] == 1
            assert data["edges"][0]["target_id"] == 2
            assert data["edges"][0]["similarity_score"] == 0.95

    def test_list_edges_with_source_filter(self, mock_db):
        """Test filtering edges by source_id."""
        mock_conn, mock_cursor = mock_db
        mock_cursor.fetchone.return_value = (5,)
        mock_cursor.fetchall.return_value = [
            (1, 2, 0.95),
            (1, 3, 0.85),
        ]

        with patch("api.main.get_db") as mock_get_db:
            mock_get_db.return_value.__enter__ = MagicMock(return_value=mock_conn)
            mock_get_db.return_value.__exit__ = MagicMock(return_value=None)

            response = client.get("/api/edges?source_id=1")
            assert response.status_code == 200
            # Just verify it doesn't error - actual filtering is DB-side

    def test_list_edges_with_min_similarity(self, mock_db):
        """Test filtering edges by minimum similarity."""
        mock_conn, mock_cursor = mock_db
        mock_cursor.fetchone.return_value = (100,)
        mock_cursor.fetchall.return_value = [
            (1, 2, 0.95),
        ]

        with patch("api.main.get_db") as mock_get_db:
            mock_get_db.return_value.__enter__ = MagicMock(return_value=mock_conn)
            mock_get_db.return_value.__exit__ = MagicMock(return_value=None)

            response = client.get("/api/edges?min_similarity=0.9")
            assert response.status_code == 200

    def test_list_edges_invalid_similarity(self):
        """Test validation of similarity range."""
        response = client.get("/api/edges?min_similarity=1.5")
        assert response.status_code == 422  # Validation error


# --- Stats Endpoint Tests ---


class TestGetStats:
    """Tests for GET /api/stats endpoint."""

    def test_get_stats_success(self, mock_db):
        """Test getting stats returns complete response."""
        mock_conn, mock_cursor = mock_db

        # Mock coordinate stats (first query)
        coord_stats = (
            29176,  # total
            29176,  # with_coords
            -10.5,  # x_min
            15.5,  # x_max
            0.5,  # x_mean
            -8.5,  # y_min
            12.5,  # y_max
            0.3,  # y_mean
            datetime(2024, 1, 1),  # first_computed
            datetime(2024, 1, 2),  # last_computed
        )

        # Mock edge stats (second query)
        edge_stats = (
            145880,  # total_edges
            29176,  # unique_sources
            29176,  # unique_targets
            0.5,  # min_similarity
            0.99,  # max_similarity
            0.75,  # avg_similarity
            datetime(2024, 1, 1),  # first_created
            datetime(2024, 1, 2),  # last_created
        )

        mock_cursor.fetchone.side_effect = [coord_stats, edge_stats]

        with patch("api.main.get_db") as mock_get_db:
            mock_get_db.return_value.__enter__ = MagicMock(return_value=mock_conn)
            mock_get_db.return_value.__exit__ = MagicMock(return_value=None)

            response = client.get("/api/stats")
            assert response.status_code == 200

            data = response.json()

            # Check coordinates section
            assert data["coordinates"]["total_documents"] == 29176
            assert data["coordinates"]["documents_with_coords"] == 29176
            assert data["coordinates"]["documents_without_coords"] == 0
            assert data["coordinates"]["x_range"] == [-10.5, 15.5]
            assert data["coordinates"]["y_range"] == [-8.5, 12.5]

            # Check edges section
            assert data["edges"]["total_edges"] == 145880
            assert data["edges"]["unique_sources"] == 29176
            assert data["edges"]["avg_similarity"] == 0.75

            # Check metadata
            assert data["embedding_dimensions"] == 1536

    def test_get_stats_empty_db(self, mock_db):
        """Test stats with empty database."""
        mock_conn, mock_cursor = mock_db

        # Empty database
        coord_stats = (0, 0, None, None, None, None, None, None, None, None)
        edge_stats = (0, None, None, None, None, None, None, None)

        mock_cursor.fetchone.side_effect = [coord_stats, edge_stats]

        with patch("api.main.get_db") as mock_get_db:
            mock_get_db.return_value.__enter__ = MagicMock(return_value=mock_conn)
            mock_get_db.return_value.__exit__ = MagicMock(return_value=None)

            response = client.get("/api/stats")
            assert response.status_code == 200

            data = response.json()
            assert data["coordinates"]["total_documents"] == 0
            assert data["coordinates"]["x_range"] is None
            assert data["edges"]["total_edges"] == 0


# --- Search Endpoint Tests ---


class TestSearchNodes:
    """Tests for GET /api/search endpoint."""

    def test_search_success(self, mock_db):
        """Test searching nodes by content."""
        mock_conn, mock_cursor = mock_db
        mock_cursor.fetchall.return_value = [
            (1, 1.5, 2.5, "Document about machine learning"),
            (2, 3.5, 4.5, "Another machine learning doc"),
        ]

        with patch("api.main.get_db") as mock_get_db:
            mock_get_db.return_value.__enter__ = MagicMock(return_value=mock_conn)
            mock_get_db.return_value.__exit__ = MagicMock(return_value=None)

            response = client.get("/api/search?q=machine%20learning")
            assert response.status_code == 200

            data = response.json()
            assert data["query"] == "machine learning"
            assert data["count"] == 2
            assert len(data["results"]) == 2

    def test_search_empty_query(self):
        """Test that empty query returns error."""
        response = client.get("/api/search?q=")
        assert response.status_code == 422  # Validation error

    def test_search_no_results(self, mock_db):
        """Test search with no matching results."""
        mock_conn, mock_cursor = mock_db
        mock_cursor.fetchall.return_value = []

        with patch("api.main.get_db") as mock_get_db:
            mock_get_db.return_value.__enter__ = MagicMock(return_value=mock_conn)
            mock_get_db.return_value.__exit__ = MagicMock(return_value=None)

            response = client.get("/api/search?q=xyznonexistent")
            assert response.status_code == 200
            assert response.json()["count"] == 0


# --- Integration-style Tests (with real FastAPI validation) ---


class TestAPIValidation:
    """Tests for API input validation."""

    def test_nodes_limit_bounds(self):
        """Test limit parameter bounds."""
        # Too low
        response = client.get("/api/nodes?limit=0")
        assert response.status_code == 422

        # Too high — one past the le=50000 bound. 50000 itself is valid, and
        # asserting 422 for it sent the request through to a real database.
        response = client.get("/api/nodes?limit=50001")
        assert response.status_code == 422

    def test_neighbors_limit_bounds(self, mock_db):
        """Test k_neighbors parameter bounds."""
        # Too high
        response = client.get("/api/nodes/1?k_neighbors=100")
        assert response.status_code == 422

    def test_similarity_bounds(self):
        """Test similarity parameter bounds."""
        # Below 0
        response = client.get("/api/edges?min_similarity=-0.5")
        assert response.status_code == 422

        # Above 1
        response = client.get("/api/edges?min_similarity=1.5")
        assert response.status_code == 422
