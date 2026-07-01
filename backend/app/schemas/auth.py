"""
NetMind AI — Auth Schemas
"""

from pydantic import EmailStr, Field

from app.schemas.common import BaseSchema, TimestampSchema


# --- Request Schemas ---
class RegisterRequest(BaseSchema):
    """User registration request."""

    email: EmailStr
    username: str = Field(min_length=3, max_length=100, pattern=r"^[a-zA-Z0-9_-]+$")
    password: str = Field(min_length=8, max_length=128)
    full_name: str = Field(min_length=1, max_length=255)


class LoginRequest(BaseSchema):
    """User login request."""

    email: EmailStr
    password: str


class GoogleOAuthRequest(BaseSchema):
    """Google OAuth callback request."""

    code: str
    redirect_uri: str | None = None


class PasswordResetRequest(BaseSchema):
    """Password reset request."""

    email: EmailStr


class PasswordResetConfirm(BaseSchema):
    """Password reset confirmation with new password."""

    token: str
    new_password: str = Field(min_length=8, max_length=128)


class ChangePasswordRequest(BaseSchema):
    """Change password request."""

    current_password: str
    new_password: str = Field(min_length=8, max_length=128)


class UpdateProfileRequest(BaseSchema):
    """Update user profile request."""

    full_name: str | None = Field(None, min_length=1, max_length=255)
    username: str | None = Field(None, min_length=3, max_length=100, pattern=r"^[a-zA-Z0-9_-]+$")
    theme: str | None = Field(None, pattern=r"^(dark|light|system)$")
    timezone: str | None = None


class CreateAPIKeyRequest(BaseSchema):
    """Create API key request."""

    name: str = Field(min_length=1, max_length=100)


class RefreshTokenRequest(BaseSchema):
    """Refresh token request."""

    refresh_token: str


# --- Response Schemas ---
class TokenResponse(BaseSchema):
    """JWT token pair response."""

    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int  # seconds


class UserResponse(TimestampSchema):
    """Public user profile response."""

    id: str
    email: str
    username: str
    full_name: str
    avatar_url: str | None = None
    auth_provider: str
    is_verified: bool
    theme: str
    timezone: str


class APIKeyResponse(TimestampSchema):
    """API key response (key is only shown once on creation)."""

    id: str
    name: str
    prefix: str
    is_active: bool
    last_used_at: str | None = None


class APIKeyCreatedResponse(APIKeyResponse):
    """Response when a new API key is created — includes the full key."""

    key: str  # Only shown once
