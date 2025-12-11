# Phase 4: Backend API

**Status**: ✅ COMPLETE

## Overview

FastAPI backend providing REST endpoints for the visualization frontend. Serves nodes (documents with 2D coordinates), edges (similarity connections), and statistics.

## Quick Start

```bash
# Start the API server
uv run uvicorn api.main:app --reload --port 8000

# View interactive docs
open http://localhost:8000/docs
```

## Endpoints

### `GET /api/nodes`

Paginated list of nodes with coordinates.

**Query Parameters:**
| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `limit` | int | 1000 | Number of nodes (1-10000) |
| `offset` | int | 0 | Pagination offset |
| `only_with_coords` | bool | true | Filter to nodes with coordinates |

**Response:**
```json
{
  "nodes": [
    {
      "id": 1,
      "x": 1.5,
      "y": 2.5,
      "content_snippet": "First 200 chars of content..."
    }
  ],
  "total": 29176,
  "limit": 1000,
  "offset": 0,
  "has_more": true
}
```

### `GET /api/nodes/{node_id}`

Single node with full content and neighbors.

**Query Parameters:**
| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `k_neighbors` | int | 5 | Number of neighbors (0-20) |

**Response:**
```json
{
  "id": 1,
  "x": 1.5,
  "y": 2.5,
  "content": "Full document content...",
  "source": "http://example.com/article",
  "computed_at": "2024-01-15T10:30:00",
  "neighbors": [
    {
      "id": 2,
      "similarity": 0.95,
      "x": 2.0,
      "y": 3.0,
      "content_snippet": "Neighbor content..."
    }
  ]
}
```

### `GET /api/edges`

Similarity edges between nodes.

**Query Parameters:**
| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `source_id` | int | null | Filter by source node |
| `target_id` | int | null | Filter by target node |
| `min_similarity` | float | null | Minimum similarity (0-1) |
| `limit` | int | 10000 | Number of edges |
| `offset` | int | 0 | Pagination offset |

**Response:**
```json
{
  "edges": [
    {
      "source_id": 1,
      "target_id": 2,
      "similarity_score": 0.95
    }
  ],
  "total": 145880,
  "limit": 10000,
  "offset": 0
}
```

### `GET /api/stats`

Overall visualization statistics.

**Response:**
```json
{
  "coordinates": {
    "total_documents": 29176,
    "documents_with_coords": 29176,
    "documents_without_coords": 0,
    "x_range": [-10.5, 15.5],
    "x_mean": 0.5,
    "y_range": [-8.5, 12.5],
    "y_mean": 0.3,
    "first_computed": "2024-01-15T10:00:00",
    "last_computed": "2024-01-15T10:30:00"
  },
  "edges": {
    "total_edges": 145880,
    "unique_sources": 29176,
    "unique_targets": 29176,
    "similarity_range": [0.5, 0.99],
    "avg_similarity": 0.75,
    "first_created": "2024-01-15T10:00:00",
    "last_created": "2024-01-15T10:30:00"
  },
  "embedding_dimensions": 1536
}
```

### `GET /api/search`

Simple text search (ILIKE).

**Query Parameters:**
| Parameter | Type | Description |
|-----------|------|-------------|
| `q` | string | Search query (required) |
| `limit` | int | Max results (default: 10) |

**Response:**
```json
{
  "query": "machine learning",
  "results": [...],
  "count": 5
}
```

### `GET /api/health`

Health check endpoint.

**Response:**
```json
{
  "status": "healthy",
  "database": "connected"
}
```

## Files

```
api/
├── __init__.py          # Package init
├── main.py              # FastAPI app with endpoints
├── models.py            # Pydantic request/response schemas
├── database.py          # Database connection utilities
├── test_api.py          # Test suite (20 tests)
└── README.md            # This file
```

## Tests

```bash
# Run all API tests
uv run pytest api/test_api.py -v

# Run specific test class
uv run pytest api/test_api.py::TestListNodes -v

# Run with coverage
uv run pytest api/test_api.py --cov=api
```

**Test Results:**
```
20 passed in 1.22s

✅ TestHealthCheck (1 test)
✅ TestListNodes (4 tests)
✅ TestGetNode (3 tests)
✅ TestListEdges (4 tests)
✅ TestGetStats (2 tests)
✅ TestSearchNodes (3 tests)
✅ TestAPIValidation (3 tests)
```

## Dependencies Added

```toml
# In pyproject.toml
"fastapi>=0.115.0"
"uvicorn[standard]>=0.32.0"
"pydantic>=2.0.0"
```

## CORS Configuration

CORS is enabled for all origins (development mode). For production, update the `allow_origins` list in `api/main.py`:

```python
app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://your-frontend-domain.com"],
    ...
)
```

## Interactive Documentation

When the server is running:

- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

## Integration with Frontend

The API is designed for Sigma.js frontend consumption:

1. **Initial load**: `GET /api/nodes?limit=10000` to load all nodes
2. **Load edges**: `GET /api/edges` to get similarity connections
3. **Node click**: `GET /api/nodes/{id}` to get full content + neighbors
4. **Search**: `GET /api/search?q=term` for text search
5. **Stats panel**: `GET /api/stats` for dashboard metrics

## Next Steps

**Phase 5**: Frontend Visualization (Sigma.js)
- Build HTML/CSS structure with graph container
- Initialize Sigma.js with WebGL rendering
- Implement node click → sidebar details
- Add search, zoom, pan interactions

**Phase 6**: Testing & Validation
- Integration tests with real database
- Visual testing of graph layout
- Performance benchmarks

**Phase 7**: Deployment
- Docker containerization
- Nginx/Caddy for static frontend
- Production CORS configuration
