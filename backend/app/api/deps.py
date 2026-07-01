"""
NetMind AI — API Dependencies
Dependency injection for authentication, database sessions, and services.
"""

from typing import Annotated

from fastapi import Depends, Header, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import verify_access_token
from app.models.database import get_db_session
from app.services.analysis_service import AnalysisService
from app.services.auth_service import AuthService
from app.services.chat_service import ChatService


async def get_session() -> AsyncSession:  # type: ignore[misc]
    """Get async database session."""
    async for session in get_db_session():
        yield session


async def get_current_user_id(
    authorization: Annotated[str | None, Header()] = None,
) -> str:
    """Extract and validate user ID from JWT token."""
    if not authorization:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authorization header required",
            headers={"WWW-Authenticate": "Bearer"},
        )

    scheme, _, token = authorization.partition(" ")
    if scheme.lower() != "bearer" or not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authorization scheme",
            headers={"WWW-Authenticate": "Bearer"},
        )

    payload = verify_access_token(token)
    if not payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token payload",
        )
    return user_id


# Type aliases for cleaner route signatures
SessionDep = Annotated[AsyncSession, Depends(get_session)]
CurrentUser = Annotated[str, Depends(get_current_user_id)]


def get_auth_service(session: SessionDep) -> AuthService:
    return AuthService(session)


def get_analysis_service(session: SessionDep) -> AnalysisService:
    return AnalysisService(session)


def get_chat_service(session: SessionDep) -> ChatService:
    return ChatService(session)


AuthServiceDep = Annotated[AuthService, Depends(get_auth_service)]
AnalysisServiceDep = Annotated[AnalysisService, Depends(get_analysis_service)]
ChatServiceDep = Annotated[ChatService, Depends(get_chat_service)]
