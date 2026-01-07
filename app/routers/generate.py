"""Video generation endpoints."""

from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.config import Settings, get_settings
from app.database import get_db
from app.models.job import Job
from app.schemas.generation import (
    GenerationError,
    JobResponse,
    TextToVideoRequest,
)
from app.services.storage import get_storage_service
from app.tasks.video_tasks import (
    generate_image_to_video,
    generate_image_to_video_local,
    generate_text_to_video,
    generate_text_to_video_local,
)

router = APIRouter(prefix="/api/generate", tags=["Generation"])

# Supported image formats for upload
SUPPORTED_IMAGE_FORMATS = {"png", "jpg", "jpeg", "webp", "gif"}
MAX_IMAGE_SIZE_MB = 20


@router.post(
    "/text-to-video",
    response_model=JobResponse,
    status_code=status.HTTP_202_ACCEPTED,
    responses={
        400: {"model": GenerationError, "description": "Invalid request"},
        503: {"model": GenerationError, "description": "Service unavailable"},
    },
)
async def create_text_to_video_job(
    request: TextToVideoRequest,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> JobResponse:
    """
    Create a new text-to-video generation job.

    The job is queued for async processing and a job ID is returned immediately.
    Use the job ID to poll for status at GET /api/jobs/{job_id}.
    """
    # Validate provider availability
    if request.provider == "cloud" and not settings.replicate_api_token:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={
                "error": "Cloud provider not configured",
                "detail": "Set REPLICATE_API_TOKEN environment variable to use cloud generation",
            },
        )

    # Validate model exists for provider
    valid_cloud_models = ["stable-video-diffusion", "modelscope-text2video"]
    valid_local_models = ["stable-video-diffusion-local", "animatediff-local"]

    if request.provider == "cloud" and request.model not in valid_cloud_models:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "error": "Invalid model for cloud provider",
                "detail": f"Valid models: {valid_cloud_models}",
            },
        )

    if request.provider == "local" and request.model not in valid_local_models:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "error": "Invalid model for local provider",
                "detail": f"Valid models: {valid_local_models}",
            },
        )

    # Create job record
    job = Job(
        prompt=request.prompt,
        negative_prompt=request.negative_prompt,
        generation_type="text-to-video",
        provider=request.provider,
        model=request.model,
        status="pending",
        settings={
            "duration": request.duration,
            "width": request.width,
            "height": request.height,
            "fps": request.fps,
            "num_frames": request.num_frames,
            "num_inference_steps": request.num_inference_steps,
            "guidance_scale": request.guidance_scale,
            "seed": request.seed,
        },
    )

    db.add(job)
    db.commit()
    db.refresh(job)

    # Queue the generation task
    if request.provider == "cloud":
        generate_text_to_video.delay(job.id)
        message = "Job queued for cloud processing"
    else:
        # Local GPU generation
        generate_text_to_video_local.delay(job.id)
        message = "Job queued for local GPU processing"

    return JobResponse(
        job_id=job.id,
        status=job.status,
        provider=job.provider,
        model=job.model,
        generation_type=job.generation_type,
        created_at=job.created_at,
        message=message,
    )


@router.post(
    "/image-to-video",
    response_model=JobResponse,
    status_code=status.HTTP_202_ACCEPTED,
    responses={
        400: {"model": GenerationError, "description": "Invalid request"},
        413: {"model": GenerationError, "description": "Image too large"},
        503: {"model": GenerationError, "description": "Service unavailable"},
    },
)
async def create_image_to_video_job(
    image: Annotated[UploadFile, File(description="Image file to animate")],
    prompt: Annotated[str | None, Form(description="Optional text prompt")] = None,
    negative_prompt: Annotated[str | None, Form(description="Things to avoid")] = None,
    provider: Annotated[str, Form(description="Provider: cloud or local")] = "cloud",
    model: Annotated[str, Form(description="Model to use")] = "stable-video-diffusion",
    fps: Annotated[int, Form(ge=4, le=30, description="Frames per second")] = 8,
    num_frames: Annotated[int, Form(ge=8, le=100, description="Number of frames")] = 25,
    motion_bucket_id: Annotated[int, Form(ge=1, le=255, description="Motion intensity")] = 127,
    noise_aug_strength: Annotated[float, Form(ge=0.0, le=1.0, description="Noise strength")] = 0.02,
    num_inference_steps: Annotated[int, Form(ge=10, le=100, description="Denoising steps")] = 25,
    seed: Annotated[int | None, Form(description="Random seed")] = None,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> JobResponse:
    """
    Create a new image-to-video generation job.

    Upload an image file to animate it into a video. The image will be stored
    and a job ID is returned immediately for async processing.

    Use the job ID to poll for status at GET /api/jobs/{job_id}.
    """
    # Validate provider availability
    if provider == "cloud" and not settings.replicate_api_token:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={
                "error": "Cloud provider not configured",
                "detail": "Set REPLICATE_API_TOKEN environment variable to use cloud generation",
            },
        )

    # Validate provider value
    if provider not in ["cloud", "local"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "error": "Invalid provider",
                "detail": "Provider must be 'cloud' or 'local'",
            },
        )

    # Validate model for provider
    valid_cloud_models = ["stable-video-diffusion", "modelscope-text2video"]
    valid_local_models = ["stable-video-diffusion-local", "animatediff-local"]

    if provider == "cloud" and model not in valid_cloud_models:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "error": "Invalid model for cloud provider",
                "detail": f"Valid models: {valid_cloud_models}",
            },
        )

    if provider == "local" and model not in valid_local_models:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "error": "Invalid model for local provider",
                "detail": f"Valid models: {valid_local_models}",
            },
        )

    # Validate image file
    if not image.filename:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"error": "No image file provided"},
        )

    # Check file extension
    ext = image.filename.rsplit(".", 1)[-1].lower() if "." in image.filename else ""
    if ext not in SUPPORTED_IMAGE_FORMATS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "error": f"Unsupported image format: {ext}",
                "detail": f"Supported formats: {', '.join(SUPPORTED_IMAGE_FORMATS)}",
            },
        )

    # Check content type
    if image.content_type and not image.content_type.startswith("image/"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"error": "File must be an image"},
        )

    # Create job first to get ID for filename
    job = Job(
        prompt=prompt or "Animate this image",
        negative_prompt=negative_prompt,
        generation_type="image-to-video",
        provider=provider,
        model=model,
        status="pending",
        settings={
            "fps": fps,
            "num_frames": num_frames,
            "motion_bucket_id": motion_bucket_id,
            "noise_aug_strength": noise_aug_strength,
            "num_inference_steps": num_inference_steps,
            "seed": seed,
        },
    )

    db.add(job)
    db.commit()
    db.refresh(job)

    # Save the uploaded image
    try:
        storage = get_storage_service()
        image_info = storage.save_uploaded_image(
            file=image.file,
            filename=image.filename,
            job_id=job.id,
        )

        # Update job with image path
        job.input_image_path = image_info["file_path"]
        db.commit()

    except ValueError as e:
        # Image validation failed
        db.delete(job)
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"error": str(e)},
        )
    except Exception as e:
        # Storage error
        db.delete(job)
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"error": f"Failed to save image: {str(e)}"},
        )

    # Queue the generation task
    if provider == "cloud":
        generate_image_to_video.delay(job.id)
        message = "Job queued for cloud processing"
    else:
        # Local GPU generation
        generate_image_to_video_local.delay(job.id)
        message = "Job queued for local GPU processing"

    return JobResponse(
        job_id=job.id,
        status=job.status,
        provider=job.provider,
        model=job.model,
        generation_type=job.generation_type,
        created_at=job.created_at,
        message=message,
    )

