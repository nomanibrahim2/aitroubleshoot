"""
NetMind AI — Authentication Service
Business logic for registration, login, OAuth, token management.
"""

from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import (
    ConflictError,
    InvalidCredentialsError,
    InvalidTokenError,
    NotFoundError,
)
from app.core.logging import get_logger
from app.core.security import (
    create_access_token,
    create_refresh_token,
    generate_api_key,
    hash_api_key,
    hash_password,
    verify_password,
    verify_refresh_token,
)
from app.repositories import UserRepository
from app.schemas.auth import (
    RegisterRequest,
    TokenResponse,
    UserResponse,
)

logger = get_logger(__name__)


class AuthService:
    """Authentication business logic."""

    def __init__(self, session: AsyncSession):
        self.user_repo = UserRepository(session)
        self.session = session

    async def register(self, data: RegisterRequest) -> tuple[UserResponse, TokenResponse]:
        """Register a new user."""
        # Check for existing user
        existing = await self.user_repo.get_by_email(data.email)
        if existing:
            raise ConflictError("Email already registered")

        existing_username = await self.user_repo.get_by_username(data.username)
        if existing_username:
            raise ConflictError("Username already taken")

        # Create user
        user = await self.user_repo.create(
            email=data.email,
            username=data.username,
            full_name=data.full_name,
            hashed_password=hash_password(data.password),
            auth_provider="local",
            is_verified=False,
        )

        tokens = self._create_tokens(user.id)
        user_response = UserResponse.model_validate(user)
        logger.info("User registered", user_id=user.id, email=user.email)
        return user_response, tokens

    async def login(self, email: str, password: str) -> tuple[UserResponse, TokenResponse]:
        """Authenticate with email and password."""
        user = await self.user_repo.get_by_email(email)
        if not user or not user.hashed_password:
            raise InvalidCredentialsError()

        if not verify_password(password, user.hashed_password):
            raise InvalidCredentialsError()

        if not user.is_active:
            raise InvalidCredentialsError()

        tokens = self._create_tokens(user.id)
        user_response = UserResponse.model_validate(user)
        logger.info("User logged in", user_id=user.id)
        return user_response, tokens

    async def google_oauth(self, google_id: str, email: str, name: str, avatar: str | None = None) -> tuple[UserResponse, TokenResponse]:
        """Handle Google OAuth login/registration."""
        user = await self.user_repo.get_by_google_id(google_id)
        if not user:
            user = await self.user_repo.get_by_email(email)
            if user:
                # Link Google account to existing user
                await self.user_repo.update(user.id, google_id=google_id, auth_provider="google")
            else:
                # Create new user from Google
                username = email.split("@")[0]
                base_username = username
                counter = 1
                while await self.user_repo.get_by_username(username):
                    username = f"{base_username}{counter}"
                    counter += 1

                user = await self.user_repo.create(
                    email=email,
                    username=username,
                    full_name=name,
                    google_id=google_id,
                    auth_provider="google",
                    avatar_url=avatar,
                    is_verified=True,
                )

        tokens = self._create_tokens(user.id)
        user_response = UserResponse.model_validate(user)
        return user_response, tokens

    async def refresh_tokens(self, refresh_token: str) -> TokenResponse:
        """Refresh access token using a valid refresh token."""
        payload = verify_refresh_token(refresh_token)
        if not payload:
            raise InvalidTokenError()

        user_id = payload.get("sub")
        if not user_id:
            raise InvalidTokenError()

        user = await self.user_repo.get_by_id(user_id)
        if not user or not user.is_active:
            raise InvalidTokenError()

        return self._create_tokens(user.id)

    async def get_user(self, user_id: str) -> UserResponse:
        """Get user profile."""
        user = await self.user_repo.get_by_id(user_id)
        if not user:
            raise NotFoundError("User", user_id)
        return UserResponse.model_validate(user)

    async def update_profile(self, user_id: str, **kwargs) -> UserResponse:
        """Update user profile."""
        user = await self.user_repo.update(user_id, **kwargs)
        if not user:
            raise NotFoundError("User", user_id)
        return UserResponse.model_validate(user)

    async def create_api_key(self, user_id: str, name: str) -> tuple[str, dict]:
        """Create a new API key for the user."""
        from app.models.user import APIKey
        key = generate_api_key()
        hashed = hash_api_key(key)
        prefix = key[:10]

        api_key = APIKey(
            user_id=user_id,
            name=name,
            hashed_key=hashed,
            prefix=prefix,
            is_active=True,
        )
        self.session.add(api_key)
        await self.session.flush()
        await self.session.refresh(api_key)

        return key, {
            "id": api_key.id,
            "name": api_key.name,
            "prefix": api_key.prefix,
            "created_at": str(api_key.created_at),
        }

    async def change_password(self, user_id: str, current_password: str, new_password: str) -> bool:
        """Change user password."""
        user = await self.user_repo.get_by_id(user_id)
        if not user or not user.hashed_password:
            raise NotFoundError("User", user_id)
        if not verify_password(current_password, user.hashed_password):
            raise InvalidCredentialsError()
        await self.user_repo.update(user_id, hashed_password=hash_password(new_password))
        return True

    @staticmethod
    def _create_tokens(user_id: str) -> TokenResponse:
        """Create access and refresh tokens."""
        from app.core.config import get_settings
        settings = get_settings()
        return TokenResponse(
            access_token=create_access_token(user_id),
            refresh_token=create_refresh_token(user_id),
            token_type="bearer",
            expires_in=settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        )
