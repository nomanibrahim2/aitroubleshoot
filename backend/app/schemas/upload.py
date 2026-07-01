"""
NetMind AI — Upload Schemas
"""

from app.schemas.common import BaseSchema, TimestampSchema


class UploadResponse(TimestampSchema):
    """File upload response."""

    id: str
    filename: str
    original_filename: str
    file_size: int
    file_type: str
    mime_type: str
    is_processed: bool
    processing_result: dict | None = None


class DashboardStats(BaseSchema):
    """Dashboard statistics."""

    total_analyses: int
    recent_analyses: int
    critical_issues: int
    high_issues: int
    medium_issues: int
    low_issues: int
    total_chats: int
    total_uploads: int
    total_reports: int
    avg_confidence: float
    analyses_by_type: dict[str, int]
    severity_distribution: dict[str, int]
    recent_activity: list[dict]


class TopologyData(BaseSchema):
    """Topology visualization data for React Flow."""

    nodes: list[dict]
    edges: list[dict]
    metadata: dict | None = None


class SearchRequest(BaseSchema):
    """Semantic search request."""

    query: str
    filters: dict | None = None
    limit: int = 20


class SearchResult(BaseSchema):
    """Search result item."""

    id: str
    title: str
    summary: str
    severity: str
    confidence: float
    relevance_score: float
    input_type: str
    created_at: str
