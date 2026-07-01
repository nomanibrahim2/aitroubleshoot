"""
NetMind AI — Upload, Device, Network, Report, and AuditLog Models
"""

from sqlalchemy import Boolean, Float, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.database import Base, TimestampMixin, UUIDMixin


class Upload(Base, UUIDMixin, TimestampMixin):
    """File upload model."""

    __tablename__ = "uploads"

    user_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    analysis_id: Mapped[str | None] = mapped_column(String, nullable=True, index=True)

    filename: Mapped[str] = mapped_column(String(500), nullable=False)
    original_filename: Mapped[str] = mapped_column(String(500), nullable=False)
    file_path: Mapped[str] = mapped_column(Text, nullable=False)
    file_size: Mapped[int] = mapped_column(Integer, nullable=False)
    file_type: Mapped[str] = mapped_column(String(50), nullable=False)  # pcap, config, log, image
    mime_type: Mapped[str] = mapped_column(String(100), nullable=False)
    checksum: Mapped[str] = mapped_column(String(64), nullable=False)

    # Processing
    is_processed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    processing_result: Mapped[dict | None] = mapped_column(JSONB, nullable=True)

    # Relationships
    user = relationship("User", back_populates="uploads")
    analysis = relationship("Analysis", back_populates="upload")

    def __repr__(self) -> str:
        return f"<Upload {self.original_filename}>"


class Device(Base, UUIDMixin, TimestampMixin):
    """Network device model for topology."""

    __tablename__ = "devices"

    user_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    device_type: Mapped[str] = mapped_column(
        String(50), nullable=False
    )  # router, switch, firewall, server, client
    hostname: Mapped[str | None] = mapped_column(String(255), nullable=True)
    ip_address: Mapped[str | None] = mapped_column(String(45), nullable=True)
    mac_address: Mapped[str | None] = mapped_column(String(17), nullable=True)
    model: Mapped[str | None] = mapped_column(String(100), nullable=True)
    os_version: Mapped[str | None] = mapped_column(String(100), nullable=True)
    serial_number: Mapped[str | None] = mapped_column(String(100), nullable=True)

    # Topology
    interfaces: Mapped[list | None] = mapped_column(JSONB, nullable=True)
    neighbors: Mapped[list | None] = mapped_column(JSONB, nullable=True)
    vlans: Mapped[list | None] = mapped_column(JSONB, nullable=True)
    routes: Mapped[list | None] = mapped_column(JSONB, nullable=True)

    # Position for topology visualization
    x_position: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    y_position: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)

    def __repr__(self) -> str:
        return f"<Device {self.name} ({self.device_type})>"


class Network(Base, UUIDMixin, TimestampMixin):
    """Network/subnet model."""

    __tablename__ = "networks"

    user_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    cidr: Mapped[str] = mapped_column(String(50), nullable=False)
    vlan_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    gateway: Mapped[str | None] = mapped_column(String(45), nullable=True)
    dns_servers: Mapped[list | None] = mapped_column(JSONB, nullable=True)
    dhcp_enabled: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    def __repr__(self) -> str:
        return f"<Network {self.name} ({self.cidr})>"


class Report(Base, UUIDMixin, TimestampMixin):
    """Generated report model."""

    __tablename__ = "reports"

    user_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    report_type: Mapped[str] = mapped_column(
        String(50), default="analysis", nullable=False
    )  # analysis, topology, comparison, audit
    status: Mapped[str] = mapped_column(
        String(20), default="pending", nullable=False
    )  # pending, generating, completed, failed

    # Content
    analysis_ids: Mapped[list | None] = mapped_column(JSONB, nullable=True)
    content: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    file_path: Mapped[str | None] = mapped_column(Text, nullable=True)
    file_size: Mapped[int | None] = mapped_column(Integer, nullable=True)

    # Relationships
    user = relationship("User", back_populates="reports")

    def __repr__(self) -> str:
        return f"<Report {self.title[:50]}>"


class AuditLog(Base, UUIDMixin, TimestampMixin):
    """Audit log for tracking user actions."""

    __tablename__ = "audit_logs"

    user_id: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    action: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    resource_type: Mapped[str] = mapped_column(String(50), nullable=False)
    resource_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    details: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    ip_address: Mapped[str | None] = mapped_column(String(45), nullable=True)
    user_agent: Mapped[str | None] = mapped_column(String(500), nullable=True)

    def __repr__(self) -> str:
        return f"<AuditLog {self.action} on {self.resource_type}>"
