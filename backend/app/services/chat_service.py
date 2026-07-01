"""
NetMind AI — Chat Service
Chat management with conversation memory, streaming, message persistence.
"""

from collections.abc import AsyncGenerator
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.engine import ai_engine
from app.core.exceptions import NotFoundError
from app.core.logging import get_logger
from app.repositories import ChatRepository

logger = get_logger(__name__)


class ChatService:
    """Chat conversation management."""

    def __init__(self, session: AsyncSession):
        self.repo = ChatRepository(session)

    async def create_chat(
        self, user_id: str, title: str | None = None, context_type: str | None = None
    ) -> dict[str, Any]:
        """Create a new chat conversation."""
        chat = await self.repo.create(
            user_id=user_id,
            title=title or "New Chat",
            context_type=context_type,
        )
        return {
            "id": chat.id,
            "title": chat.title,
            "context_type": chat.context_type,
            "message_count": 0,
            "created_at": str(chat.created_at),
            "updated_at": str(chat.updated_at),
            "is_archived": False,
            "is_pinned": False,
            "total_tokens": 0,
        }

    async def list_chats(self, user_id: str, skip: int = 0, limit: int = 50) -> list[dict]:
        """List user's chat conversations."""
        chats = await self.repo.get_user_chats(user_id, skip=skip, limit=limit)
        return [
            {
                "id": c.id,
                "title": c.title,
                "message_count": c.message_count,
                "is_pinned": c.is_pinned,
                "is_archived": c.is_archived,
                "created_at": str(c.created_at),
                "updated_at": str(c.updated_at),
            }
            for c in chats
        ]

    async def get_chat(self, chat_id: str, user_id: str) -> dict[str, Any]:
        """Get a chat with all messages."""
        chat = await self.repo.get_with_messages(chat_id)
        if not chat or chat.user_id != user_id:
            raise NotFoundError("Chat", chat_id)
        return {
            "id": chat.id,
            "title": chat.title,
            "context_type": chat.context_type,
            "message_count": chat.message_count,
            "total_tokens": chat.total_tokens,
            "is_archived": chat.is_archived,
            "is_pinned": chat.is_pinned,
            "created_at": str(chat.created_at),
            "updated_at": str(chat.updated_at),
            "messages": [
                {
                    "id": m.id,
                    "role": m.role,
                    "content": m.content,
                    "confidence": m.confidence,
                    "citations": m.citations,
                    "tokens_used": m.tokens_used,
                    "model_used": m.model_used,
                    "has_attachment": m.has_attachment,
                    "created_at": str(m.created_at),
                    "updated_at": str(m.updated_at),
                    "chat_id": m.chat_id,
                    "structured_data": m.structured_data,
                    "attachment_type": m.attachment_type,
                    "attachment_name": m.attachment_name,
                }
                for m in (chat.messages or [])
            ],
        }

    async def send_message(
        self, chat_id: str, user_id: str, content: str
    ) -> dict[str, Any]:
        """Send a message and get AI response (non-streaming)."""
        chat = await self.repo.get_with_messages(chat_id)
        if not chat or chat.user_id != user_id:
            raise NotFoundError("Chat", chat_id)

        # Save user message
        user_msg = await self.repo.add_message(
            chat_id=chat_id,
            role="user",
            content=content,
        )

        # Build message history for context
        messages = [
            {"role": m.role, "content": m.content}
            for m in (chat.messages or [])
        ]
        messages.append({"role": "user", "content": content})

        # Get AI response
        response = await ai_engine.chat(messages)

        # Save assistant message
        assistant_msg = await self.repo.add_message(
            chat_id=chat_id,
            role="assistant",
            content=response["content"],
            tokens_used=response.get("tokens_used", 0),
            model_used=response.get("model"),
        )

        # Update chat metadata
        new_count = (chat.message_count or 0) + 2
        new_tokens = (chat.total_tokens or 0) + response.get("tokens_used", 0)

        # Auto-title from first message
        title = chat.title
        if chat.message_count == 0:
            title = content[:80] + ("..." if len(content) > 80 else "")

        await self.repo.update(
            chat_id,
            message_count=new_count,
            total_tokens=new_tokens,
            title=title,
        )

        return {
            "user_message": {
                "id": user_msg.id,
                "role": "user",
                "content": content,
                "created_at": str(user_msg.created_at),
                "updated_at": str(user_msg.updated_at),
                "chat_id": user_msg.chat_id,
                "confidence": None,
                "citations": None,
                "structured_data": None,
                "tokens_used": 0,
                "model_used": None,
                "has_attachment": False,
                "attachment_type": None,
                "attachment_name": None,
            },
            "assistant_message": {
                "id": assistant_msg.id,
                "role": "assistant",
                "content": response["content"],
                "tokens_used": response.get("tokens_used", 0),
                "model_used": response.get("model"),
                "created_at": str(assistant_msg.created_at),
                "updated_at": str(assistant_msg.updated_at),
                "chat_id": assistant_msg.chat_id,
                "confidence": None,
                "citations": None,
                "structured_data": None,
                "has_attachment": False,
                "attachment_type": None,
                "attachment_name": None,
            },
        }

    async def stream_message(
        self, chat_id: str, user_id: str, content: str
    ) -> AsyncGenerator[str, None]:
        """Send a message and stream AI response."""
        chat = await self.repo.get_with_messages(chat_id)
        if not chat or chat.user_id != user_id:
            raise NotFoundError("Chat", chat_id)

        # Save user message
        await self.repo.add_message(chat_id=chat_id, role="user", content=content)

        # Build history
        messages = [
            {"role": m.role, "content": m.content}
            for m in (chat.messages or [])
        ]
        messages.append({"role": "user", "content": content})

        # Stream response
        full_response = ""
        async for chunk in ai_engine.chat_stream(messages):
            full_response += chunk
            yield chunk

        # Save the complete assistant message
        await self.repo.add_message(
            chat_id=chat_id,
            role="assistant",
            content=full_response,
        )

        # Update counts
        await self.repo.update(
            chat_id,
            message_count=(chat.message_count or 0) + 2,
            title=content[:80] if chat.message_count == 0 else chat.title,
        )

    async def delete_chat(self, chat_id: str, user_id: str) -> bool:
        """Delete a chat and all its messages."""
        chat = await self.repo.get_by_id(chat_id)
        if not chat or chat.user_id != user_id:
            raise NotFoundError("Chat", chat_id)
        return await self.repo.delete(chat_id)
