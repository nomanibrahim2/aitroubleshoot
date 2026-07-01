"""
NetMind AI — Chat API Routes
"""

import json

from fastapi import APIRouter, HTTPException, WebSocket, WebSocketDisconnect

from app.api.deps import ChatServiceDep, CurrentUser
from app.core.exceptions import NotFoundError
from app.core.security import verify_access_token
from app.models.database import async_session_factory
from app.schemas.chat import ChatCreateRequest, MessageCreateRequest
from app.services.chat_service import ChatService

router = APIRouter(prefix="/chats", tags=["Chat"])


@router.post("", status_code=201)
async def create_chat(
    data: ChatCreateRequest,
    user_id: CurrentUser,
    service: ChatServiceDep,
):
    """Create a new chat conversation."""
    return await service.create_chat(user_id, data.title, data.context_type)


@router.get("")
async def list_chats(user_id: CurrentUser, service: ChatServiceDep):
    """List all chat conversations."""
    return await service.list_chats(user_id)


@router.get("/{chat_id}")
async def get_chat(chat_id: str, user_id: CurrentUser, service: ChatServiceDep):
    """Get a chat with full message history."""
    try:
        return await service.get_chat(chat_id, user_id)
    except NotFoundError as e:
        raise HTTPException(status_code=e.status_code, detail=e.message)


@router.post("/{chat_id}/messages")
async def send_message(
    chat_id: str,
    data: MessageCreateRequest,
    user_id: CurrentUser,
    service: ChatServiceDep,
):
    """Send a message and get AI response (non-streaming)."""
    try:
        return await service.send_message(chat_id, user_id, data.content)
    except NotFoundError as e:
        raise HTTPException(status_code=e.status_code, detail=e.message)


@router.delete("/{chat_id}")
async def delete_chat(chat_id: str, user_id: CurrentUser, service: ChatServiceDep):
    """Delete a chat and all its messages."""
    try:
        await service.delete_chat(chat_id, user_id)
        return {"success": True, "message": "Chat deleted"}
    except NotFoundError as e:
        raise HTTPException(status_code=e.status_code, detail=e.message)


@router.websocket("/{chat_id}/stream")
async def stream_chat(websocket: WebSocket, chat_id: str):
    """WebSocket endpoint for streaming AI responses."""
    await websocket.accept()

    # Authenticate via query param or first message
    try:
        # Expect auth token in first message
        auth_data = await websocket.receive_text()
        auth = json.loads(auth_data)
        token = auth.get("token", "")
        payload = verify_access_token(token)
        if not payload:
            await websocket.send_json({"type": "error", "content": "Invalid token"})
            await websocket.close(code=4001)
            return
        user_id = payload["sub"]
    except Exception:
        await websocket.send_json({"type": "error", "content": "Authentication required"})
        await websocket.close(code=4001)
        return

    try:
        while True:
            # Receive user message
            data = await websocket.receive_text()
            message = json.loads(data)
            content = message.get("content", "")

            if not content:
                await websocket.send_json({"type": "error", "content": "Empty message"})
                continue

            # Stream response
            async with async_session_factory() as session:
                service = ChatService(session)
                try:
                    async for chunk in service.stream_message(chat_id, user_id, content):
                        await websocket.send_json({
                            "type": "token",
                            "content": chunk,
                        })
                    await websocket.send_json({"type": "done", "content": ""})
                    await session.commit()
                except NotFoundError:
                    await websocket.send_json({
                        "type": "error",
                        "content": "Chat not found",
                    })
                except Exception as e:
                    await websocket.send_json({
                        "type": "error",
                        "content": f"Error: {str(e)}",
                    })

    except WebSocketDisconnect:
        pass
    except Exception:
        try:
            await websocket.close()
        except Exception:
            pass
