"""FastAPI backend for visualization API.

Provides endpoints for accessing nodes (documents with coordinates),
edges (similarity connections), and statistics.

Usage:
    uv run uvicorn api.main:app --reload --port 8000
"""

import re
from collections import Counter
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from api.database import get_db

# Stopwords for keyword extraction
STOPWORDS = {
    "the",
    "a",
    "an",
    "and",
    "or",
    "but",
    "in",
    "on",
    "at",
    "to",
    "for",
    "of",
    "with",
    "by",
    "from",
    "as",
    "is",
    "was",
    "are",
    "were",
    "been",
    "be",
    "have",
    "has",
    "had",
    "do",
    "does",
    "did",
    "will",
    "would",
    "could",
    "should",
    "may",
    "might",
    "must",
    "shall",
    "can",
    "need",
    "dare",
    "ought",
    "used",
    "it",
    "its",
    "this",
    "that",
    "these",
    "those",
    "i",
    "you",
    "he",
    "she",
    "we",
    "they",
    "what",
    "which",
    "who",
    "whom",
    "when",
    "where",
    "why",
    "how",
    "all",
    "each",
    "every",
    "both",
    "few",
    "more",
    "most",
    "other",
    "some",
    "such",
    "no",
    "nor",
    "not",
    "only",
    "own",
    "same",
    "so",
    "than",
    "too",
    "very",
    "just",
    "also",
    "now",
    "here",
    "there",
    "then",
    "once",
    "if",
    "about",
    "into",
    "through",
    "during",
    "before",
    "after",
    "above",
    "below",
    "between",
    "under",
    "again",
    "further",
    "while",
    "your",
    "our",
    "their",
    "my",
    "his",
    "her",
    "any",
    "up",
    "down",
    "out",
    "off",
    "over",
    "under",
    "http",
    "https",
    "www",
    "com",
    "org",
    "medium",
}

# Frontend directory path
FRONTEND_DIR = Path(__file__).parent.parent / "frontend"
from api.models import (
    CoordinateStats,
    Edge,
    EdgesResponse,
    EdgeStats,
    Neighbor,
    NodeBase,
    NodeDetail,
    PaginatedNodesResponse,
    StatsResponse,
)

app = FastAPI(
    title="Know-Sys Visualization API",
    description="API for accessing document embeddings visualization data",
    version="1.0.0",
)

# Enable CORS for frontend access
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# --- Helper Functions ---


def extract_keywords(text: str, top_n: int = 8) -> list[str]:
    """Extract significant keywords from text.

    Uses simple word frequency, filtering stopwords and short words.
    Returns unique, meaningful terms.
    """
    if not text:
        return []

    # Tokenize: extract words, lowercase
    words = re.findall(r"\b[a-zA-Z]{4,}\b", text.lower())

    # Filter stopwords
    words = [w for w in words if w not in STOPWORDS]

    # Count frequencies
    freq = Counter(words)

    # Get top N most common
    return [word for word, _ in freq.most_common(top_n)]


def get_contrasting_keywords(
    content_a: str, content_b: str, top_n: int = 5
) -> tuple[list[str], list[str]]:
    """Get keywords unique to each document (not shared).

    Returns (unique_to_a, unique_to_b) - the contrasting terms.
    """
    keywords_a = set(extract_keywords(content_a, top_n=15))
    keywords_b = set(extract_keywords(content_b, top_n=15))

    # Find unique keywords (not in the other document)
    unique_a = keywords_a - keywords_b
    unique_b = keywords_b - keywords_a

    # Return top N of each
    return list(unique_a)[:top_n], list(unique_b)[:top_n]


def truncate_content(content: str, max_length: int = 200) -> str:
    """Truncate content to max_length, adding ellipsis if needed."""
    if not content:
        return ""
    if len(content) <= max_length:
        return content
    return content[: max_length - 3] + "..."


# --- Endpoints ---


@app.get("/api/nodes", response_model=PaginatedNodesResponse)
def list_nodes(
    limit: int = Query(1000, ge=1, le=50000, description="Number of nodes to return"),
    offset: int = Query(0, ge=0, description="Offset for pagination"),
    only_with_coords: bool = Query(
        True, description="Only return nodes with coordinates"
    ),
):
    """Get paginated list of nodes with coordinates.

    Returns nodes sorted by ID with their 2D coordinates and content snippet.
    """
    with get_db() as conn:
        with conn.cursor() as cur:
            # Build query based on filter
            where_clause = ""
            if only_with_coords:
                where_clause = "WHERE x_coord IS NOT NULL AND y_coord IS NOT NULL"

            # Get total count
            cur.execute(f"SELECT COUNT(*) FROM documents {where_clause}")
            total = cur.fetchone()[0]

            # Get paginated nodes
            cur.execute(
                f"""
                SELECT id, x_coord, y_coord, content
                FROM documents
                {where_clause}
                ORDER BY id
                LIMIT %s OFFSET %s
                """,
                (limit, offset),
            )

            nodes = []
            for row in cur.fetchall():
                doc_id, x, y, content = row
                nodes.append(
                    NodeBase(
                        id=doc_id,
                        x=float(x) if x is not None else None,
                        y=float(y) if y is not None else None,
                        content_snippet=truncate_content(content or ""),
                    )
                )

            return PaginatedNodesResponse(
                nodes=nodes,
                total=total,
                limit=limit,
                offset=offset,
                has_more=offset + len(nodes) < total,
            )


@app.get("/api/nodes/{node_id}", response_model=NodeDetail)
def get_node(
    node_id: int,
    k_neighbors: int = Query(
        5, ge=0, le=20, description="Number of neighbors to return"
    ),
):
    """Get detailed information about a single node.

    Returns full content, coordinates, and K nearest neighbors.
    """
    with get_db() as conn:
        with conn.cursor() as cur:
            # Get the node
            cur.execute(
                """
                SELECT id, x_coord, y_coord, content, metadata, computed_at
                FROM documents
                WHERE id = %s
                """,
                (node_id,),
            )
            row = cur.fetchone()

            if not row:
                raise HTTPException(status_code=404, detail=f"Node {node_id} not found")

            doc_id, x, y, content, metadata, computed_at = row

            # Extract source info from metadata if available
            source = None
            if metadata and isinstance(metadata, dict):
                source_url = metadata.get("source_url")
                source_path = metadata.get("source_path")
                title = metadata.get("title")
                # Build combined source string with all info
                parts = []
                if title:
                    parts.append(f"title:{title}")
                if source_url:
                    parts.append(f"url:{source_url}")
                if source_path:
                    parts.append(f"path:{source_path}")
                source = "|".join(parts) if parts else None

            # Get neighbors from edges table
            neighbors = []
            if k_neighbors > 0:
                cur.execute(
                    """
                    SELECT e.target_id, e.similarity_score, d.x_coord, d.y_coord, d.content
                    FROM edges e
                    JOIN documents d ON e.target_id = d.id
                    WHERE e.source_id = %s
                    ORDER BY e.similarity_score DESC
                    LIMIT %s
                    """,
                    (node_id, k_neighbors),
                )

                for neighbor_row in cur.fetchall():
                    target_id, similarity, nx, ny, ncontent = neighbor_row

                    # Compute contrasting keywords
                    your_kw, their_kw = get_contrasting_keywords(
                        content or "", ncontent or "", top_n=5
                    )

                    neighbors.append(
                        Neighbor(
                            id=target_id,
                            similarity=float(similarity),
                            x=float(nx) if nx is not None else None,
                            y=float(ny) if ny is not None else None,
                            content_snippet=truncate_content(ncontent or ""),
                            your_keywords=your_kw,
                            their_keywords=their_kw,
                        )
                    )

            return NodeDetail(
                id=doc_id,
                x=float(x) if x is not None else None,
                y=float(y) if y is not None else None,
                content=content or "",
                source=source,
                computed_at=computed_at,
                neighbors=neighbors,
            )


@app.get("/api/edges", response_model=EdgesResponse)
def list_edges(
    source_id: int | None = Query(None, description="Filter by source node ID"),
    target_id: int | None = Query(None, description="Filter by target node ID"),
    min_similarity: float | None = Query(
        None, ge=0, le=1, description="Minimum similarity threshold"
    ),
    limit: int = Query(10000, ge=1, le=200000, description="Number of edges to return"),
    offset: int = Query(0, ge=0, description="Offset for pagination"),
):
    """Get edges (similarity connections) between nodes.

    Can filter by source node, target node, or minimum similarity score.
    """
    with get_db() as conn:
        with conn.cursor() as cur:
            # Build query with filters
            conditions = []
            params = []

            if source_id is not None:
                conditions.append("source_id = %s")
                params.append(source_id)

            if target_id is not None:
                conditions.append("target_id = %s")
                params.append(target_id)

            if min_similarity is not None:
                conditions.append("similarity_score >= %s")
                params.append(min_similarity)

            where_clause = ""
            if conditions:
                where_clause = "WHERE " + " AND ".join(conditions)

            # Get total count
            cur.execute(f"SELECT COUNT(*) FROM edges {where_clause}", params)
            total = cur.fetchone()[0]

            # Get paginated edges
            cur.execute(
                f"""
                SELECT source_id, target_id, similarity_score
                FROM edges
                {where_clause}
                ORDER BY source_id, similarity_score DESC
                LIMIT %s OFFSET %s
                """,
                params + [limit, offset],
            )

            edges = [
                Edge(
                    source_id=row[0],
                    target_id=row[1],
                    similarity_score=float(row[2]),
                )
                for row in cur.fetchall()
            ]

            return EdgesResponse(
                edges=edges,
                total=total,
                limit=limit,
                offset=offset,
            )


@app.get("/api/stats", response_model=StatsResponse)
def get_stats():
    """Get overall statistics about the visualization data.

    Returns coordinate statistics, edge statistics, and metadata.
    """
    with get_db() as conn:
        with conn.cursor() as cur:
            # Get coordinate stats
            cur.execute(
                """
                SELECT 
                    COUNT(*) as total,
                    COUNT(x_coord) as with_coords,
                    MIN(x_coord) as x_min,
                    MAX(x_coord) as x_max,
                    AVG(x_coord) as x_mean,
                    MIN(y_coord) as y_min,
                    MAX(y_coord) as y_max,
                    AVG(y_coord) as y_mean,
                    MIN(computed_at) as first_computed,
                    MAX(computed_at) as last_computed
                FROM documents
                """
            )
            coord_row = cur.fetchone()

            coord_stats = CoordinateStats(
                total_documents=coord_row[0],
                documents_with_coords=coord_row[1],
                documents_without_coords=coord_row[0] - coord_row[1],
                x_range=(float(coord_row[2]), float(coord_row[3]))
                if coord_row[2] is not None
                else None,
                x_mean=float(coord_row[4]) if coord_row[4] is not None else None,
                y_range=(float(coord_row[5]), float(coord_row[6]))
                if coord_row[5] is not None
                else None,
                y_mean=float(coord_row[7]) if coord_row[7] is not None else None,
                first_computed=coord_row[8],
                last_computed=coord_row[9],
            )

            # Get edge stats
            cur.execute(
                """
                SELECT 
                    COUNT(*) as total_edges,
                    COUNT(DISTINCT source_id) as unique_sources,
                    COUNT(DISTINCT target_id) as unique_targets,
                    MIN(similarity_score) as min_similarity,
                    MAX(similarity_score) as max_similarity,
                    AVG(similarity_score) as avg_similarity,
                    MIN(created_at) as first_created,
                    MAX(created_at) as last_created
                FROM edges
                """
            )
            edge_row = cur.fetchone()

            edge_stats = EdgeStats(
                total_edges=edge_row[0],
                unique_sources=edge_row[1] or 0,
                unique_targets=edge_row[2] or 0,
                similarity_range=(float(edge_row[3]), float(edge_row[4]))
                if edge_row[3] is not None
                else None,
                avg_similarity=float(edge_row[5]) if edge_row[5] is not None else None,
                first_created=edge_row[6],
                last_created=edge_row[7],
            )

            return StatsResponse(
                coordinates=coord_stats,
                edges=edge_stats,
                embedding_dimensions=1536,
            )


@app.get("/api/health")
def health_check():
    """Health check endpoint."""
    with get_db() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT 1")
            return {"status": "healthy", "database": "connected"}


# --- Search Endpoint (Optional - for semantic search) ---


@app.get("/api/search")
def search_nodes(
    q: str = Query(..., min_length=1, description="Search query"),
    limit: int = Query(20, ge=1, le=200, description="Number of results"),
):
    """Search nodes by content (simple text search).

    For semantic search with embeddings, use the RAG query endpoint.
    """
    with get_db() as conn:
        with conn.cursor() as cur:
            # Simple ILIKE search for now
            cur.execute(
                """
                SELECT id, x_coord, y_coord, content
                FROM documents
                WHERE content ILIKE %s
                ORDER BY id
                LIMIT %s
                """,
                (f"%{q}%", limit),
            )

            nodes = []
            for row in cur.fetchall():
                doc_id, x, y, content = row
                nodes.append(
                    NodeBase(
                        id=doc_id,
                        x=float(x) if x is not None else None,
                        y=float(y) if y is not None else None,
                        content_snippet=truncate_content(content or ""),
                    )
                )

            return {"query": q, "results": nodes, "count": len(nodes)}


# --- Static Files & Frontend ---


@app.get("/")
def serve_frontend():
    """Serve the frontend index.html."""
    return FileResponse(FRONTEND_DIR / "index.html")


# Mount static files (CSS, JS) - must be after API routes
app.mount("/", StaticFiles(directory=FRONTEND_DIR), name="static")
