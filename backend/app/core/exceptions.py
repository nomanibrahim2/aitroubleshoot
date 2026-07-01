"""
NetMind AI — Custom Exception Hierarchy
Structured error responses for the entire application.
"""

from typing import Any


class NetMindError(Exception):
    """Base exception for all NetMind AI errors."""

    def __init__(
        self,
        message: str = "An unexpected error occurred",
        status_code: int = 500,
        error_code: str = "INTERNAL_ERROR",
        details: dict[str, Any] | None = None,
    ):
        self.message = message
        self.status_code = status_code
        self.error_code = error_code
        self.details = details or {}
        super().__init__(self.message)


# --- Authentication Errors ---
class AuthenticationError(NetMindError):
    """Raised when authentication fails."""

    def __init__(self, message: str = "Authentication failed"):
        super().__init__(message=message, status_code=401, error_code="AUTH_FAILED")


class InvalidCredentialsError(AuthenticationError):
    """Raised for invalid email/password."""

    def __init__(self):
        super().__init__(message="Invalid email or password")


class TokenExpiredError(AuthenticationError):
    """Raised when a JWT token has expired."""

    def __init__(self):
        super().__init__(message="Token has expired")


class InvalidTokenError(AuthenticationError):
    """Raised when a JWT token is invalid."""

    def __init__(self):
        super().__init__(message="Invalid or malformed token")


# --- Authorization Errors ---
class ForbiddenError(NetMindError):
    """Raised when the user lacks permissions."""

    def __init__(self, message: str = "You do not have permission to perform this action"):
        super().__init__(message=message, status_code=403, error_code="FORBIDDEN")


# --- Resource Errors ---
class NotFoundError(NetMindError):
    """Raised when a resource is not found."""

    def __init__(self, resource: str = "Resource", resource_id: str | int | None = None):
        detail = f"{resource} not found"
        if resource_id:
            detail = f"{resource} with id '{resource_id}' not found"
        super().__init__(message=detail, status_code=404, error_code="NOT_FOUND")


class ConflictError(NetMindError):
    """Raised when there is a resource conflict (e.g., duplicate email)."""

    def __init__(self, message: str = "Resource already exists"):
        super().__init__(message=message, status_code=409, error_code="CONFLICT")


# --- Validation Errors ---
class ValidationError(NetMindError):
    """Raised when input validation fails."""

    def __init__(self, message: str = "Invalid input", details: dict[str, Any] | None = None):
        super().__init__(
            message=message, status_code=422, error_code="VALIDATION_ERROR", details=details
        )


# --- File Upload Errors ---
class FileTooLargeError(NetMindError):
    """Raised when an uploaded file exceeds the size limit."""

    def __init__(self, max_size_mb: int = 50):
        super().__init__(
            message=f"File exceeds maximum size of {max_size_mb}MB",
            status_code=413,
            error_code="FILE_TOO_LARGE",
        )


class UnsupportedFileTypeError(NetMindError):
    """Raised when an uploaded file type is not supported."""

    def __init__(self, extension: str):
        super().__init__(
            message=f"File type '{extension}' is not supported",
            status_code=415,
            error_code="UNSUPPORTED_FILE_TYPE",
        )


# --- Rate Limiting ---
class RateLimitExceededError(NetMindError):
    """Raised when a rate limit is exceeded."""

    def __init__(self, retry_after: int = 60):
        super().__init__(
            message=f"Rate limit exceeded. Try again in {retry_after} seconds.",
            status_code=429,
            error_code="RATE_LIMIT_EXCEEDED",
            details={"retry_after": retry_after},
        )


# --- AI Service Errors ---
class AIServiceError(NetMindError):
    """Raised when the AI service encounters an error."""

    def __init__(self, message: str = "AI service is temporarily unavailable"):
        super().__init__(message=message, status_code=503, error_code="AI_SERVICE_ERROR")


class AIConfidenceError(NetMindError):
    """Raised when AI confidence is too low to provide a diagnosis."""

    def __init__(self):
        super().__init__(
            message="I cannot confidently determine the issue.",
            status_code=200,
            error_code="LOW_CONFIDENCE",
        )


# --- Parser Errors ---
class ParsingError(NetMindError):
    """Raised when parsing network output fails."""

    def __init__(self, parser_type: str, message: str = "Failed to parse input"):
        super().__init__(
            message=f"{parser_type} parser: {message}",
            status_code=422,
            error_code="PARSING_ERROR",
            details={"parser": parser_type},
        )
