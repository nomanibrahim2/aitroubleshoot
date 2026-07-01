"""
NetMind AI — Rate Limiting Middleware
Redis-based rate limiting per user/IP.
"""

import time
from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
from app.core.config import get_settings
from app.core.exceptions import RateLimitExceededError

settings = get_settings()

class RateLimitMiddleware(BaseHTTPMiddleware):
    """Redis-backed rate limiting middleware."""

    async def dispatch(self, request: Request, call_next):
        # Allow rate-limiting checks
        # Skip health check & docs
        path = request.url.path
        if path.startswith("/health") or path.startswith("/api/docs") or path.startswith("/api/openapi.json"):
            return await call_next(request)

        # Get client identifier (User ID or IP)
        # Note: JWT parsing can be done or rely on IP as fallback
        client_ip = request.client.host if request.client else "unknown"
        
        is_exceeded = False
        retry_after = 60
        
        try:
            import redis
            r = redis.Redis(host=settings.REDIS_HOST, port=settings.REDIS_PORT, db=settings.REDIS_DB, socket_timeout=1)
            
            # Simple token bucket / fixed window rate limiting
            current_time = int(time.time())
            key = f"rate_limit:{client_ip}:{current_time // 60}"
            
            count = r.incr(key)
            if count == 1:
                r.expire(key, 60)
                
            if count > settings.RATE_LIMIT_PER_MINUTE:
                is_exceeded = True
                retry_after = 60 - (current_time % 60)
                
        except ImportError:
            # redis package is not installed
            pass
        except Exception:
            # redis connection or server issue
            pass
            
        if is_exceeded:
            raise RateLimitExceededError(retry_after=retry_after)
            
        return await call_next(request)
