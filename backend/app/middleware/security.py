"""
NetMind AI — Security Middleware
Input sanitization, SQL Injection guards, Prompt Injection protection.
"""

import re
from fastapi import Request, HTTPException, status
from starlette.middleware.base import BaseHTTPMiddleware
from app.core.logging import get_logger

logger = get_logger(__name__)

# Basic detection patterns
SQL_INJECTION_PATTERNS = [
    r"union\s+select",
    r"select\s+.*\s+from",
    r"insert\s+into",
    r"delete\s+from",
    r"drop\s+table",
    r"update\s+.*\s+set",
    r"';\s*--",
    r'"\s*or\s*"\d+"="\d+',
    r"'\s*or\s*'\d+'='\d+",
]

PROMPT_INJECTION_PATTERNS = [
    r"ignore\s+all\s+previous\s+instructions",
    r"system\s+override",
    r"you\s+must\s+now\s+act\s+as",
    r"disregard\s+the\s+instructions",
    r"bypass\s+the\s+rules",
]

class SecurityMiddleware(BaseHTTPMiddleware):
    """Protects application against input sanitization threats, SQLi, and Prompt Injection."""

    async def dispatch(self, request: Request, call_next):
        # We only inspect POST/PUT requests body for injection vectors
        if request.method in ["POST", "PUT", "PATCH"]:
            # Duplicate the body to read it without consuming it
            body = await request.body()
            body_text = body.decode(errors="ignore")

            # 1. SQL Injection Check
            for pattern in SQL_INJECTION_PATTERNS:
                if re.search(pattern, body_text, re.IGNORECASE):
                    logger.warning("Potential SQL Injection detected", path=request.url.path, pattern=pattern)
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail="Invalid characters or query patterns detected in input."
                    )

            # 2. Prompt Injection Check for chat & analyses
            if "/chat" in request.url.path or "/analyses" in request.url.path:
                for pattern in PROMPT_INJECTION_PATTERNS:
                    if re.search(pattern, body_text, re.IGNORECASE):
                        logger.warning("Potential Prompt Injection detected", path=request.url.path, pattern=pattern)
                        raise HTTPException(
                            status_code=status.HTTP_400_BAD_REQUEST,
                            detail="Input violates model safety constraints."
                        )

        # Proceed
        return await call_next(request)
