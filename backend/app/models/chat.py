"""
NetMind AI — Chat & Message Models
"""

from sqlalchemy import Boolean, Float, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.database import Base, TimestampMixin, UUIDMixin


class Chat(Base, UUIDMixin, TimestampMixin):
    """Chat conversation model."""

    __tablename__ = "chats"

    user_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(500), default="New Chat", nullable=False)
    is_archived: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_pinned: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    message_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    total_tokens: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    # Context
    context_type: Mapped[str | None] = mapped_column(
        String(50), nullable=True
    )  # analysis, general, troubleshooting
    context_data: Mapped[dict | None] = mapped_column(JSONB, nullable=True)

    # Relationships
    user = relationship("User", back_populates="chats")
    messages = relationship(
        "Message", back_populates="chat", cascade="all, delete-orphan",
        order_by="Message.created_at",
    )

    def __repr__(self) -> str:
        return f"<Chat {self.title[:50]}>"


class Message(Base, UUIDMixin, TimestampMixin):
    """Chat message model."""

    __tablename__ = "messages"

    chat_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    role: Mapped[str] = mapped_column(
        String(20), nullable=False
    )  # user, assistant, system
    content: Mapped[str] = mapped_column(Text, nullable=False)

    # AI metadata
    confidence: Mapped[float | None] = mapped_column(Float, nullable=True)
    citations: Mapped[list | None] = mapped_column(JSONB, nullable=True)
    structured_data: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    tokens_used: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    model_used: Mapped[str | None] = mapped_column(String(50), nullable=True)

    # Attachments
    has_attachment: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    attachment_type: Mapped[str | None] = mapped_column(String(50), nullable=True)
    attachment_name: Mapped[str | None] = mapped_column(String(255), nullable=True)

    # Relationships
    chat = relationship("Chat", back_populates="messages")

    def __repr__(self) -> str:
        return f"<Message {self.role}: {self.content[:50]}>"
