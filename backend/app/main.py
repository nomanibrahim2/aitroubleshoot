"""
NetMind AI — FastAPI Application
Main application factory with middleware, CORS, routing, and lifespan.
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.v1.analyses import router as analyses_router
from app.api.v1.auth import router as auth_router
from app.api.v1.chat import router as chat_router
from app.api.v1.dashboard import (
    config_diff_router,
    dashboard_router,
    search_router,
    topology_router,
    uploads_router,
)
from app.core.config import get_settings
from app.core.exceptions import NetMindError
from app.core.logging import get_logger, setup_logging

settings = get_settings()
logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan — startup and shutdown."""
    setup_logging()
    logger.info(
        "Starting NetMind AI",
        version=settings.APP_VERSION,
        environment=settings.ENVIRONMENT,
    )
    yield
    logger.info("Shutting down NetMind AI")


def create_app() -> FastAPI:
    """Application factory."""
    app = FastAPI(
        title=settings.APP_NAME,
        version=settings.APP_VERSION,
        description=settings.APP_DESCRIPTION,
        docs_url="/api/docs",
        redoc_url="/api/redoc",
        openapi_url="/api/openapi.json",
        lifespan=lifespan,
    )

    # --- CORS & Middlewares ---
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    
    from app.middleware.rate_limit import RateLimitMiddleware
    from app.middleware.security import SecurityMiddleware
    
    app.add_middleware(RateLimitMiddleware)
    app.add_middleware(SecurityMiddleware)

    # --- Exception Handlers ---
    @app.exception_handler(NetMindError)
    async def netmind_error_handler(request: Request, exc: NetMindError):
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "success": False,
                "error_code": exc.error_code,
                "message": exc.message,
                "details": exc.details,
            },
        )

    @app.exception_handler(Exception)
    async def generic_error_handler(request: Request, exc: Exception):
        logger.error("Unhandled exception", error=str(exc), path=str(request.url))
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={
                "success": False,
                "error_code": "INTERNAL_ERROR",
                "message": "An unexpected error occurred",
                "details": {},
            },
        )

    # --- Routes ---
    prefix = settings.API_V1_PREFIX

    app.include_router(auth_router, prefix=prefix)
    app.include_router(analyses_router, prefix=prefix)
    app.include_router(chat_router, prefix=prefix)
    app.include_router(dashboard_router, prefix=prefix)
    app.include_router(search_router, prefix=prefix)
    app.include_router(config_diff_router, prefix=prefix)
    app.include_router(topology_router, prefix=prefix)
    app.include_router(uploads_router, prefix=prefix)

    # --- Health Check ---
    @app.get("/health", tags=["Health"])
    async def health_check():
        return {
            "status": "healthy",
            "version": settings.APP_VERSION,
            "environment": settings.ENVIRONMENT,
        }

    @app.get("/", tags=["Root"])
    async def root():
        return {
            "name": settings.APP_NAME,
            "version": settings.APP_VERSION,
            "docs": "/api/docs",
        }

    return app


app = create_app()
