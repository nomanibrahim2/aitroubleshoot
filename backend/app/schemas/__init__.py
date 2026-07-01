"""NetMind AI — Schemas package."""

from app.schemas.analysis import (
    AnalysisCreateRequest,
    AnalysisListItem,
    AnalysisResponse,
    ConfigDiffRequest,
    ConfigDiffResponse,
)
from app.schemas.auth import (
    APIKeyCreatedResponse,
    APIKeyResponse,
    ChangePasswordRequest,
    CreateAPIKeyRequest,
    GoogleOAuthRequest,
    LoginRequest,
    PasswordResetConfirm,
    PasswordResetRequest,
    RefreshTokenRequest,
    RegisterRequest,
    TokenResponse,
    UpdateProfileRequest,
    UserResponse,
)
from app.schemas.chat import (
    ChatCreateRequest,
    ChatDetailResponse,
    ChatListItem,
    ChatResponse,
    MessageCreateRequest,
    MessageResponse,
    StreamChunk,
)
from app.schemas.common import (
    AIdiagnosisResponse,
    ErrorResponse,
    HealthResponse,
    PaginatedResponse,
    SuccessResponse,
)
from app.schemas.upload import (
    DashboardStats,
    SearchRequest,
    SearchResult,
    TopologyData,
    UploadResponse,
)

__all__ = [
    "AnalysisCreateRequest", "AnalysisListItem", "AnalysisResponse",
    "ConfigDiffRequest", "ConfigDiffResponse",
    "APIKeyCreatedResponse", "APIKeyResponse", "ChangePasswordRequest",
    "CreateAPIKeyRequest", "GoogleOAuthRequest", "LoginRequest",
    "PasswordResetConfirm", "PasswordResetRequest", "RefreshTokenRequest",
    "RegisterRequest", "TokenResponse", "UpdateProfileRequest", "UserResponse",
    "ChatCreateRequest", "ChatDetailResponse", "ChatListItem", "ChatResponse",
    "MessageCreateRequest", "MessageResponse", "StreamChunk",
    "AIdiagnosisResponse", "ErrorResponse", "HealthResponse",
    "PaginatedResponse", "SuccessResponse",
    "DashboardStats", "SearchRequest", "SearchResult", "TopologyData", "UploadResponse",
]
