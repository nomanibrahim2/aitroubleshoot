"""
NetMind AI — Chat Schemas
"""

from pydantic import Field

from app.schemas.common import BaseSchema, TimestampSchema


# --- Request Schemas ---
class ChatCreateRequest(BaseSchema):
    """Create a new chat conversation."""

    title: str | None = Field(None, max_length=500)
    context_type: str | None = Field(
        None, pattern=r"^(analysis|general|troubleshooting)$"
    )
    context_data: dict | None = None


class MessageCreateRequest(BaseSchema):
    """Send a message in a chat."""

    content: str = Field(..., min_length=1, max_length=50_000)
    attachment_type: str | None = None
    attachment_name: str | None = None


# --- Response Schemas ---
class MessageResponse(TimestampSchema):
    """Chat message response."""

    id: str
    chat_id: str
    role: str
    content: str
    confidence: float | None = None
    citations: list[dict] | None = None
    structured_data: dict | None = None
    tokens_used: int
    model_used: str | None = None
    has_attachment: bool
    attachment_type: str | None = None
    attachment_name: str | None = None


class ChatResponse(TimestampSchema):
    """Chat conversation response."""

    id: str
    title: str
    is_archived: bool
    is_pinned: bool
    message_count: int
    total_tokens: int
    context_type: str | None = None


class ChatDetailResponse(ChatResponse):
    """Chat with full message history."""

    messages: list[MessageResponse] = []


class ChatListItem(TimestampSchema):
    """Condensed chat for sidebar list."""

    id: str
    title: str
    message_count: int
    is_pinned: bool
    is_archived: bool


class StreamChunk(BaseSchema):
    """Streaming response chunk."""

    type: str  # token, done, error
    content: str = ""
    metadata: dict | None = None
