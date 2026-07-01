"""
NetMind AI — Common Schemas
Shared Pydantic models used across the application.
"""

from datetime import datetime
from typing import Any, Generic, TypeVar

from pydantic import BaseModel, ConfigDict

T = TypeVar("T")


class BaseSchema(BaseModel):
    """Base schema with common configuration."""

    model_config = ConfigDict(
        from_attributes=True,
        str_strip_whitespace=True,
        populate_by_name=True,
    )


class TimestampSchema(BaseSchema):
    """Schema with timestamp fields."""

    created_at: datetime
    updated_at: datetime


class PaginatedResponse(BaseSchema, Generic[T]):
    """Paginated response wrapper."""

    items: list[T]
    total: int
    page: int
    page_size: int
    total_pages: int
    has_next: bool
    has_previous: bool


class SuccessResponse(BaseSchema):
    """Generic success response."""

    success: bool = True
    message: str = "Operation completed successfully"
    data: Any | None = None


class ErrorResponse(BaseSchema):
    """Structured error response."""

    success: bool = False
    error_code: str
    message: str
    details: dict[str, Any] = {}


class HealthResponse(BaseSchema):
    """Health check response."""

    status: str = "healthy"
    version: str
    environment: str
    services: dict[str, str] = {}


class AIdiagnosisResponse(BaseSchema):
    """Structured AI diagnosis output — every AI response returns this shape."""

    summary: str
    root_cause: str
    severity: str  # critical, high, medium, low, info
    confidence: float  # 0.0 to 1.0
    affected_devices: list[str] = []
    recommended_commands: list[str] = []
    fix_steps: list[str] = []
    verification: list[str] = []
    references: list[str] = []
    security_implications: str | None = None
    performance_implications: str | None = None
    possible_causes: list[str] = []
    evidence: list[str] = []
