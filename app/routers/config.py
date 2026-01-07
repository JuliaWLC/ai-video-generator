"""Configuration endpoint - exposes available models and settings."""

from typing import Any

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from app.config import Settings, get_settings

router = APIRouter(prefix="/api", tags=["Configuration"])


class ModelInfo(BaseModel):
    """Information about an available model."""

    id: str
    name: str
    provider: str
    type: list[str]  # text-to-video, image-to-video
    description: str
    gpu_required: bool
    default_settings: dict[str, Any]


class ProviderInfo(BaseModel):
    """Information about a provider."""

    id: str
    name: str
    available: bool
    message: str | None = None


class VideoDefaults(BaseModel):
    """Default video generation settings."""

    duration: int
    width: int
    height: int
    fps: int
    num_frames: int


class ConfigResponse(BaseModel):
    """Configuration response schema."""

    providers: list[ProviderInfo]
    models: list[ModelInfo]
    defaults: VideoDefaults
    supported_image_formats: list[str]
    max_video_size_mb: int


# Available models configuration
AVAILABLE_MODELS: list[ModelInfo] = [
    ModelInfo(
        id="stable-video-diffusion",
        name="Stable Video Diffusion",
        provider="cloud",
        type=["text-to-video", "image-to-video"],
        description="High-quality video generation from Stability AI via Replicate",
        gpu_required=False,
        default_settings={
            "motion_bucket_id": 127,
            "cond_aug": 0.02,
            "decoding_t": 7,
        },
    ),
    ModelInfo(
        id="modelscope-text2video",
        name="ModelScope Text-to-Video",
        provider="cloud",
        type=["text-to-video"],
        description="Text-to-video model from ModelScope via Replicate",
        gpu_required=False,
        default_settings={
            "num_inference_steps": 50,
        },
    ),
    ModelInfo(
        id="stable-video-diffusion-local",
        name="Stable Video Diffusion (Local)",
        provider="local",
        type=["text-to-video", "image-to-video"],
        description="Run Stable Video Diffusion locally with GPU",
        gpu_required=True,
        default_settings={
            "motion_bucket_id": 127,
            "noise_aug_strength": 0.02,
            "num_inference_steps": 25,
        },
    ),
    ModelInfo(
        id="animatediff-local",
        name="AnimateDiff (Local)",
        provider="local",
        type=["text-to-video"],
        description="AnimateDiff for text-to-video, runs locally with GPU",
        gpu_required=True,
        default_settings={
            "num_inference_steps": 25,
            "guidance_scale": 7.5,
        },
    ),
]


@router.get("/config", response_model=ConfigResponse)
async def get_config(settings: Settings = Depends(get_settings)) -> ConfigResponse:
    """
    Get API configuration.

    Returns available providers, models, and default settings.
    """
    # Build provider list with availability status
    providers = [
        ProviderInfo(
            id="cloud",
            name="Replicate (Cloud)",
            available=settings.is_cloud_available,
            message="Ready" if settings.is_cloud_available else "Set REPLICATE_API_TOKEN to enable",
        ),
        ProviderInfo(
            id="local",
            name="Local GPU",
            available=settings.is_local_available,
            message="Available (requires NVIDIA GPU for generation)",
        ),
    ]

    # Filter models based on provider availability
    available_models = []
    for model in AVAILABLE_MODELS:
        if model.provider == "cloud" and settings.is_cloud_available:
            available_models.append(model)
        elif model.provider == "local" and settings.is_local_available:
            available_models.append(model)
        elif model.provider == "cloud" and not settings.is_cloud_available:
            # Still include but mark as unavailable in response
            available_models.append(model)
        elif model.provider == "local":
            available_models.append(model)

    return ConfigResponse(
        providers=providers,
        models=available_models,
        defaults=VideoDefaults(
            duration=settings.default_video_duration,
            width=settings.default_video_width,
            height=settings.default_video_height,
            fps=settings.default_video_fps,
            num_frames=settings.default_num_frames,
        ),
        supported_image_formats=["png", "jpg", "jpeg", "webp"],
        max_video_size_mb=settings.max_video_size_mb,
    )

