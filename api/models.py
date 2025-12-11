"""Pydantic models for API request/response schemas."""

from datetime import datetime

from pydantic import BaseModel, Field

# --- Node Models ---


class NodeBase(BaseModel):
    """Base node representation for list views."""

    id: int
    x: float | None = Field(None, description="X coordinate (UMAP projection)")
    y: float | None = Field(None, description="Y coordinate (UMAP projection)")
    content_snippet: str = Field(
        ..., description="First 200 chars of content", max_length=200
    )


class NodeDetail(BaseModel):
    """Detailed node representation with full content and neighbors."""

    id: int
    x: float | None = Field(None, description="X coordinate (UMAP projection)")
    y: float | None = Field(None, description="Y coordinate (UMAP projection)")
    content: str = Field(..., description="Full document content")
    source: str | None = Field(None, description="Source URL or file path")
    computed_at: datetime | None = Field(
        None, description="When coordinates were computed"
    )
    neighbors: list["Neighbor"] = Field(
        default_factory=list, description="K-nearest neighbors"
    )


class Neighbor(BaseModel):
    """Neighbor node with similarity score and contrasting keywords."""

    id: int
    similarity: float = Field(..., ge=0, le=1, description="Cosine similarity score")
    x: float | None = None
    y: float | None = None
    content_snippet: str = Field(..., max_length=200)
    # Contrasting keywords: what makes this neighbor different
    your_keywords: list[str] = Field(
        default_factory=list, description="Keywords unique to the source document"
    )
    their_keywords: list[str] = Field(
        default_factory=list, description="Keywords unique to this neighbor"
    )


# --- Edge Models ---


class Edge(BaseModel):
    """Edge between two nodes."""

    source_id: int
    target_id: int
    similarity_score: float = Field(..., ge=0, le=1)


class EdgesResponse(BaseModel):
    """Response for edges endpoint."""

    edges: list[Edge]
    total: int
    limit: int
    offset: int


# --- Pagination Models ---


class PaginatedNodesResponse(BaseModel):
    """Paginated response for nodes list."""

    nodes: list[NodeBase]
    total: int
    limit: int
    offset: int
    has_more: bool


# --- Stats Models ---


class CoordinateStats(BaseModel):
    """Statistics about coordinates."""

    total_documents: int
    documents_with_coords: int
    documents_without_coords: int
    x_range: tuple[float, float] | None = None
    x_mean: float | None = None
    y_range: tuple[float, float] | None = None
    y_mean: float | None = None
    first_computed: datetime | None = None
    last_computed: datetime | None = None


class EdgeStats(BaseModel):
    """Statistics about edges."""

    total_edges: int
    unique_sources: int
    unique_targets: int
    similarity_range: tuple[float, float] | None = None
    avg_similarity: float | None = None
    first_created: datetime | None = None
    last_created: datetime | None = None


class StatsResponse(BaseModel):
    """Overall statistics response."""

    coordinates: CoordinateStats
    edges: EdgeStats
    embedding_dimensions: int = 1536


# Rebuild models to resolve forward references
NodeDetail.model_rebuild()
