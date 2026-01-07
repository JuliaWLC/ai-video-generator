"""FastAPI application entry point."""

from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.database import init_db
from app.routers import config, generate, health, jobs, models, videos


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Application lifespan handler."""
    # Startup
    settings = get_settings()
    print(f"🚀 Starting AI Video Generator API")
    print(f"   Provider: {settings.default_provider}")
    print(f"   Cloud available: {settings.is_cloud_available}")
    print(f"   Debug mode: {settings.debug}")

    # Initialize database
    try:
        init_db()
        print("   Database initialized ✓")
    except Exception as e:
        print(f"   Database initialization error: {e}")

    yield

    # Shutdown
    print("👋 Shutting down AI Video Generator API")


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    settings = get_settings()

    app = FastAPI(
        title="AI Video Generator",
        description="Generate videos from text prompts and images using AI models",
        version="0.1.0",
        docs_url="/docs",
        redoc_url="/redoc",
        lifespan=lifespan,
    )

    # CORS middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],  # Configure appropriately for production
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Include routers
    app.include_router(health.router)
    app.include_router(config.router)
    app.include_router(generate.router)
    app.include_router(jobs.router)
    app.include_router(videos.router)
    app.include_router(models.router)

    return app


# Create app instance
app = create_app()


@app.get("/", include_in_schema=False)
async def root():
    """Root endpoint - redirects to docs."""
    return {
        "message": "AI Video Generator API",
        "docs": "/docs",
        "health": "/health",
        "config": "/api/config",
    }

