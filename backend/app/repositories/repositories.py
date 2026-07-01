"""
NetMind AI — Specialized Repositories
"""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models import Analysis, AuditLog, Chat, Message, Report, Upload, User
from app.repositories.base import BaseRepository


class UserRepository(BaseRepository[User]):
    """Repository for User operations."""

    def __init__(self, session: AsyncSession):
        super().__init__(User, session)

    async def get_by_email(self, email: str) -> User | None:
        result = await self.session.execute(
            select(User).where(User.email == email)
        )
        return result.scalar_one_or_none()

    async def get_by_username(self, username: str) -> User | None:
        result = await self.session.execute(
            select(User).where(User.username == username)
        )
        return result.scalar_one_or_none()

    async def get_by_google_id(self, google_id: str) -> User | None:
        result = await self.session.execute(
            select(User).where(User.google_id == google_id)
        )
        return result.scalar_one_or_none()


class AnalysisRepository(BaseRepository[Analysis]):
    """Repository for Analysis operations."""

    def __init__(self, session: AsyncSession):
        super().__init__(Analysis, session)

    async def get_user_analyses(
        self, user_id: str, *, skip: int = 0, limit: int = 20,
        severity: str | None = None, input_type: str | None = None,
        favorites_only: bool = False,
    ):
        query = select(Analysis).where(Analysis.user_id == user_id)
        if severity:
            query = query.where(Analysis.severity == severity)
        if input_type:
            query = query.where(Analysis.input_type == input_type)
        if favorites_only:
            query = query.where(Analysis.is_favorite.is_(True))
        query = query.order_by(Analysis.created_at.desc()).offset(skip).limit(limit)
        result = await self.session.execute(query)
        return result.scalars().all()

    async def get_severity_counts(self, user_id: str) -> dict[str, int]:
        from sqlalchemy import func
        result = await self.session.execute(
            select(Analysis.severity, func.count())
            .where(Analysis.user_id == user_id)
            .group_by(Analysis.severity)
        )
        return dict(result.all())


class ChatRepository(BaseRepository[Chat]):
    """Repository for Chat operations."""

    def __init__(self, session: AsyncSession):
        super().__init__(Chat, session)

    async def get_user_chats(self, user_id: str, *, skip: int = 0, limit: int = 50):
        query = (
            select(Chat)
            .where(Chat.user_id == user_id)
            .order_by(Chat.is_pinned.desc(), Chat.updated_at.desc())
            .offset(skip)
            .limit(limit)
        )
        result = await self.session.execute(query)
        return result.scalars().all()

    async def get_with_messages(self, chat_id: str) -> Chat | None:
        query = (
            select(Chat)
            .where(Chat.id == chat_id)
            .options(selectinload(Chat.messages))
        )
        result = await self.session.execute(query)
        return result.scalar_one_or_none()

    async def add_message(self, **kwargs) -> Message:
        message = Message(**kwargs)
        self.session.add(message)
        await self.session.flush()
        await self.session.refresh(message)
        return message


class UploadRepository(BaseRepository[Upload]):
    def __init__(self, session: AsyncSession):
        super().__init__(Upload, session)


class ReportRepository(BaseRepository[Report]):
    def __init__(self, session: AsyncSession):
        super().__init__(Report, session)


class AuditLogRepository(BaseRepository[AuditLog]):
    def __init__(self, session: AsyncSession):
        super().__init__(AuditLog, session)

    async def log_action(
        self, *, user_id: str | None, action: str,
        resource_type: str, resource_id: str | None = None,
        details: dict | None = None, ip_address: str | None = None,
        user_agent: str | None = None,
    ) -> AuditLog:
        return await self.create(
            user_id=user_id, action=action, resource_type=resource_type,
            resource_id=resource_id, details=details,
            ip_address=ip_address, user_agent=user_agent,
        )
