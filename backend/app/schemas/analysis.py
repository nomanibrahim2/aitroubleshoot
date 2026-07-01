"""
NetMind AI — Analysis Schemas
"""

from pydantic import Field

from app.schemas.common import BaseSchema, TimestampSchema


# --- Request Schemas ---
class AnalysisCreateRequest(BaseSchema):
    """Submit text for analysis."""

    title: str | None = Field(None, max_length=500)
    input_type: str = Field(
        ...,
        pattern=r"^(cisco|linux|windows|syslog|config|general)$",
        description="Type of network input",
    )
    input_command: str | None = Field(None, max_length=200)
    raw_input: str = Field(..., min_length=10, max_length=100_000)


class ConfigDiffRequest(BaseSchema):
    """Compare two configurations."""

    config_a: str = Field(..., min_length=10, max_length=100_000)
    config_b: str = Field(..., min_length=10, max_length=100_000)
    config_type: str = Field(
        default="cisco",
        pattern=r"^(cisco|linux|firewall|generic)$",
    )


# --- Response Schemas ---
class AnalysisResponse(TimestampSchema):
    """Full analysis result response."""

    id: str
    title: str
    description: str | None = None
    input_type: str
    input_command: str | None = None

    # AI Diagnosis
    summary: str | None = None
    root_cause: str | None = None
    severity: str
    confidence: float
    affected_devices: list[str] | None = None
    recommended_commands: list[str] | None = None
    fix_steps: list[str] | None = None
    verification_steps: list[str] | None = None
    references: list[str] | None = None
    security_implications: str | None = None
    performance_implications: str | None = None

    # Metadata
    status: str
    ai_model: str | None = None
    tokens_used: int
    processing_time_ms: int
    is_favorite: bool


class AnalysisListItem(TimestampSchema):
    """Condensed analysis for list views."""

    id: str
    title: str
    input_type: str
    severity: str
    confidence: float
    status: str
    is_favorite: bool


class ConfigDiffResponse(BaseSchema):
    """Configuration comparison result."""

    differences: list[dict]
    summary: str
    security_changes: list[str]
    routing_changes: list[str]
    acl_changes: list[str]
    vlan_changes: list[str]
    nat_changes: list[str]
    severity: str
    recommendations: list[str]
