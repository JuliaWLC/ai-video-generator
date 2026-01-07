"""Health check endpoint."""

from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from app.config import Settings, get_settings

router = APIRouter(tags=["Health"])


class HealthResponse(BaseModel):
    """Health check response schema."""

    status: str
    timestamp: str
    version: str
    services: dict[str, Any]


class ServiceStatus(BaseModel):
    """Individual service status."""

    status: str
    message: str | None = None


@router.get("/health", response_model=HealthResponse)
async def health_check(settings: Settings = Depends(get_settings)) -> HealthResponse:
    """
    Health check endpoint.

    Returns the current status of the API and its dependent services.
    """
    # Check Redis connection
    redis_status = await _check_redis(settings.redis_url)

    # Check if providers are configured
    cloud_status = ServiceStatus(
        status="configured" if settings.is_cloud_available else "not_configured",
        message="Replicate API token set" if settings.is_cloud_available else "Missing REPLICATE_API_TOKEN",
    )

    local_status = ServiceStatus(
        status="available",
        message="Local inference available (GPU required for generation)",
    )

    return HealthResponse(
        status="healthy",
        timestamp=datetime.now(timezone.utc).isoformat(),
        version="0.1.0",
        services={
            "redis": redis_status.model_dump(),
            "cloud_provider": cloud_status.model_dump(),
            "local_provider": local_status.model_dump(),
        },
    )


async def _check_redis(redis_url: str) -> ServiceStatus:
    """Check Redis connection status."""
    try:
        import redis.asyncio as aioredis

        client = aioredis.from_url(redis_url)
        await client.ping()
        await client.aclose()
        return ServiceStatus(status="connected", message="Redis is responding")
    except Exception as e:
        return ServiceStatus(status="disconnected", message=str(e))

