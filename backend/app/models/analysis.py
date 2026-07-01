"""
NetMind AI — Analysis Model
"""

from sqlalchemy import Boolean, Float, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.database import Base, TimestampMixin, UUIDMixin


class Analysis(Base, UUIDMixin, TimestampMixin):
    """Network analysis result model."""

    __tablename__ = "analyses"

    user_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Input
    input_type: Mapped[str] = mapped_column(
        String(50), nullable=False, index=True
    )  # cisco, linux, windows, syslog, pcap, config
    input_command: Mapped[str | None] = mapped_column(String(200), nullable=True)
    raw_input: Mapped[str] = mapped_column(Text, nullable=False)
    parsed_data: Mapped[dict | None] = mapped_column(JSONB, nullable=True)

    # AI Diagnosis
    summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    root_cause: Mapped[str | None] = mapped_column(Text, nullable=True)
    severity: Mapped[str] = mapped_column(
        String(20), default="info", nullable=False
    )  # critical, high, medium, low, info
    confidence: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    affected_devices: Mapped[list | None] = mapped_column(JSONB, nullable=True)
    recommended_commands: Mapped[list | None] = mapped_column(JSONB, nullable=True)
    fix_steps: Mapped[list | None] = mapped_column(JSONB, nullable=True)
    verification_steps: Mapped[list | None] = mapped_column(JSONB, nullable=True)
    references: Mapped[list | None] = mapped_column(JSONB, nullable=True)
    security_implications: Mapped[str | None] = mapped_column(Text, nullable=True)
    performance_implications: Mapped[str | None] = mapped_column(Text, nullable=True)

    # AI metadata
    ai_model: Mapped[str | None] = mapped_column(String(50), nullable=True)
    tokens_used: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    processing_time_ms: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    # Status
    status: Mapped[str] = mapped_column(
        String(20), default="pending", nullable=False
    )  # pending, processing, completed, failed
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_favorite: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    # Relationships
    user = relationship("User", back_populates="analyses")
    upload = relationship("Upload", back_populates="analysis", uselist=False)

    def __repr__(self) -> str:
        return f"<Analysis {self.title[:50]}>"
