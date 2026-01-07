"""Model management endpoints."""

from fastapi import APIRouter, BackgroundTasks, HTTPException, status
from pydantic import BaseModel

router = APIRouter(prefix="/api/models", tags=["Models"])


class ModelInfo(BaseModel):
    """Model information."""

    id: str
    name: str
    model_id: str
    supports_text_to_video: bool
    supports_image_to_video: bool
    min_vram_gb: int
    description: str


class ModelListResponse(BaseModel):
    """List of available models."""

    models: list[ModelInfo]
    device: str
    device_available: bool


class DownloadRequest(BaseModel):
    """Request to download models."""

    models: list[str] | None = None


class DownloadStatus(BaseModel):
    """Status of model downloads."""

    status: str
    message: str
    models: list[str] | None = None


class DeviceInfo(BaseModel):
    """Device information."""

    device: str
    dtype: str
    cache_dir: str
    cuda_version: str | None = None
    gpu_name: str | None = None
    gpu_memory_total: str | None = None
    gpu_memory_allocated: str | None = None
    mps_available: bool | None = None


@router.get("/local", response_model=ModelListResponse)
async def list_local_models():
    """List available local models and device info."""
    try:
        from app.services.local_generator import get_local_generator

        generator = get_local_generator()

        return ModelListResponse(
            models=[ModelInfo(**m) for m in generator.get_supported_models()],
            device=generator.device,
            device_available=generator.is_available(),
        )
    except ImportError as e:
        # PyTorch not installed - return empty but valid response
        return ModelListResponse(
            models=[
                ModelInfo(
                    id="stable-video-diffusion",
                    name="Stable Video Diffusion (SVD-XT)",
                    model_id="stabilityai/stable-video-diffusion-img2vid-xt",
                    supports_text_to_video=False,
                    supports_image_to_video=True,
                    min_vram_gb=12,
                    description="High-quality image-to-video generation (requires PyTorch)",
                ),
                ModelInfo(
                    id="modelscope-text2video",
                    name="ModelScope Text2Video",
                    model_id="ali-vilab/text-to-video-ms-1.7b",
                    supports_text_to_video=True,
                    supports_image_to_video=False,
                    min_vram_gb=8,
                    description="Text-to-video generation (requires PyTorch)",
                ),
                ModelInfo(
                    id="animatediff",
                    name="AnimateDiff",
                    model_id="guoyww/animatediff-motion-adapter-v1-5-2",
                    supports_text_to_video=True,
                    supports_image_to_video=False,
                    min_vram_gb=8,
                    description="Text-to-video with motion adapter (requires PyTorch)",
                ),
            ],
            device="cpu",
            device_available=False,
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get local models: {str(e)}",
        )


@router.get("/local/device", response_model=DeviceInfo)
async def get_device_info():
    """Get detailed device information."""
    try:
        from app.services.local_generator import get_local_generator

        generator = get_local_generator()
        info = generator.get_device_info()

        return DeviceInfo(**info)
    except ImportError:
        # PyTorch not installed
        return DeviceInfo(
            device="cpu",
            dtype="float16",
            cache_dir="./models",
            cuda_version=None,
            gpu_name=None,
            gpu_memory_total=None,
            gpu_memory_allocated=None,
            mps_available=None,
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get device info: {str(e)}",
        )


@router.post("/local/download", response_model=DownloadStatus)
async def download_models(
    request: DownloadRequest,
    background_tasks: BackgroundTasks,
):
    """
    Start downloading models in the background.

    Models are large (5-10GB each) and download can take 10-30 minutes.
    This endpoint starts the download in the background and returns immediately.
    """
    try:
        from app.services.local_generator import get_local_generator

        generator = get_local_generator()

        # Validate model IDs if specified
        valid_ids = {m["id"] for m in generator.get_supported_models()}
        if request.models:
            invalid = set(request.models) - valid_ids
            if invalid:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Invalid model IDs: {invalid}. Valid: {valid_ids}",
                )

        # Start download in background
        def download_task():
            generator.download_models(request.models)

        background_tasks.add_task(download_task)

        models_to_download = request.models or list(valid_ids)

        return DownloadStatus(
            status="started",
            message=f"Download started for {len(models_to_download)} models. This may take 10-30 minutes.",
            models=models_to_download,
        )
    except ImportError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="PyTorch is required for local model download. Install with: pip install torch torchvision",
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to start download: {str(e)}",
        )


@router.post("/local/clear-cache", response_model=DownloadStatus)
async def clear_gpu_cache():
    """Clear GPU memory cache."""
    try:
        from app.services.local_generator import get_local_generator

        generator = get_local_generator()
        generator.clear_gpu_memory()

        return DownloadStatus(
            status="success",
            message="GPU memory cache cleared",
        )
    except ImportError:
        return DownloadStatus(
            status="success",
            message="No GPU cache to clear (PyTorch not installed)",
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to clear cache: {str(e)}",
        )

