"""
NetMind AI — Auth API Routes
"""

from fastapi import APIRouter, HTTPException, status

from app.api.deps import AuthServiceDep, CurrentUser
from app.core.exceptions import ConflictError, InvalidCredentialsError, InvalidTokenError, NotFoundError
from app.schemas.auth import (
    ChangePasswordRequest,
    CreateAPIKeyRequest,
    LoginRequest,
    RefreshTokenRequest,
    RegisterRequest,
    UpdateProfileRequest,
)
from app.schemas.common import SuccessResponse

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", status_code=status.HTTP_201_CREATED)
async def register(data: RegisterRequest, service: AuthServiceDep):
    """Register a new user account."""
    try:
        user, tokens = await service.register(data)
        return {"user": user, "tokens": tokens}
    except ConflictError as e:
        raise HTTPException(status_code=e.status_code, detail=e.message)


@router.post("/login")
async def login(data: LoginRequest, service: AuthServiceDep):
    """Login with email and password."""
    try:
        user, tokens = await service.login(data.email, data.password)
        return {"user": user, "tokens": tokens}
    except InvalidCredentialsError as e:
        raise HTTPException(status_code=e.status_code, detail=e.message)


@router.post("/refresh")
async def refresh_token(data: RefreshTokenRequest, service: AuthServiceDep):
    """Refresh access token."""
    try:
        tokens = await service.refresh_tokens(data.refresh_token)
        return tokens
    except InvalidTokenError as e:
        raise HTTPException(status_code=e.status_code, detail=e.message)


@router.get("/me")
async def get_profile(user_id: CurrentUser, service: AuthServiceDep):
    """Get current user profile."""
    try:
        return await service.get_user(user_id)
    except NotFoundError as e:
        raise HTTPException(status_code=e.status_code, detail=e.message)


@router.put("/me")
async def update_profile(
    data: UpdateProfileRequest, user_id: CurrentUser, service: AuthServiceDep
):
    """Update current user profile."""
    update_data = data.model_dump(exclude_unset=True)
    try:
        return await service.update_profile(user_id, **update_data)
    except NotFoundError as e:
        raise HTTPException(status_code=e.status_code, detail=e.message)


@router.post("/change-password")
async def change_password(
    data: ChangePasswordRequest, user_id: CurrentUser, service: AuthServiceDep
):
    """Change current user's password."""
    try:
        await service.change_password(user_id, data.current_password, data.new_password)
        return SuccessResponse(message="Password changed successfully")
    except (InvalidCredentialsError, NotFoundError) as e:
        raise HTTPException(status_code=e.status_code, detail=e.message)


@router.post("/api-keys", status_code=status.HTTP_201_CREATED)
async def create_api_key(
    data: CreateAPIKeyRequest, user_id: CurrentUser, service: AuthServiceDep
):
    """Create a new API key. The full key is only shown once."""
    key, metadata = await service.create_api_key(user_id, data.name)
    return {"key": key, **metadata}
