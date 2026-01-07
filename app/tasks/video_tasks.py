"""Celery tasks for video generation."""

import os
from datetime import datetime, timezone

import httpx

from app.config import get_settings
from app.database import get_session_factory
from app.models.job import Job
from app.models.video import Video
from app.services.cloud_generator import CloudVideoGenerator
from app.tasks.celery_app import celery_app

settings = get_settings()


def get_job(job_id: str) -> Job | None:
    """Get job from database."""
    SessionLocal = get_session_factory()
    db = SessionLocal()
    try:
        return db.query(Job).filter(Job.id == job_id).first()
    finally:
        db.close()


def update_job_status(
    job_id: str,
    status: str,
    progress: int = 0,
    error_message: str | None = None,
    video_url: str | None = None,
    video_path: str | None = None,
    external_id: str | None = None,
    started_at: datetime | None = None,
    completed_at: datetime | None = None,
    video_id: str | None = None,
) -> None:
    """Update job status in database."""
    SessionLocal = get_session_factory()
    db = SessionLocal()
    try:
        job = db.query(Job).filter(Job.id == job_id).first()
        if job:
            job.status = status
            job.progress = progress
            if error_message:
                job.error_message = error_message
            if video_url:
                job.video_url = video_url
            if video_path:
                job.video_path = video_path
            if external_id:
                job.external_id = external_id
            if started_at:
                job.started_at = started_at
            if completed_at:
                job.completed_at = completed_at
            if video_id:
                job.video_id = video_id
            db.commit()
    finally:
        db.close()


def create_video_record(
    job_id: str,
    file_path: str,
    prompt: str,
    provider: str,
    model: str,
    generation_type: str,
    settings_dict: dict,
) -> str:
    """Create a Video record for the generated video."""
    SessionLocal = get_session_factory()
    db = SessionLocal()
    try:
        # Get file info
        file_size = os.path.getsize(file_path) if os.path.exists(file_path) else 0

        video = Video(
            job_id=job_id,
            file_path=file_path,
            prompt=prompt,
            provider=provider,
            model=model,
            generation_type=generation_type,
            width=settings_dict.get("width", 1024),
            height=settings_dict.get("height", 576),
            fps=settings_dict.get("fps", 8),
            duration=settings_dict.get("num_frames", 25) / settings_dict.get("fps", 8),
            file_size=file_size,
        )
        db.add(video)
        db.commit()
        return video.id
    finally:
        db.close()


def download_video(url: str, job_id: str) -> str:
    """Download video from URL and save to storage."""
    storage_path = settings.storage_path
    os.makedirs(storage_path, exist_ok=True)

    filename = f"{job_id}.mp4"
    filepath = os.path.join(storage_path, filename)

    with httpx.Client(timeout=300) as client:
        response = client.get(url)
        response.raise_for_status()

        with open(filepath, "wb") as f:
            f.write(response.content)

    return filepath


@celery_app.task(bind=True, max_retries=3)
def generate_text_to_video(self, job_id: str) -> dict:
    """
    Generate video from text prompt using cloud provider.

    Args:
        job_id: The job ID to process

    Returns:
        dict with status and video path
    """
    # Get job from database
    SessionLocal = get_session_factory()
    db = SessionLocal()

    try:
        job = db.query(Job).filter(Job.id == job_id).first()
        if not job:
            return {"status": "failed", "error": "Job not found"}

        # Update status to processing
        update_job_status(
            job_id,
            status="processing",
            progress=10,
            started_at=datetime.now(timezone.utc),
        )

        # Initialize generator
        generator = CloudVideoGenerator()

        # Check if provider is available
        if not generator.is_available():
            update_job_status(
                job_id,
                status="failed",
                error_message="Cloud provider not configured. Set REPLICATE_API_TOKEN.",
            )
            return {"status": "failed", "error": "Provider not available"}

        # Generate video
        update_job_status(job_id, status="processing", progress=20)

        result = generator.generate_text_to_video(
            prompt=job.prompt,
            negative_prompt=job.negative_prompt,
            model=job.model,
            settings=job.settings,
        )

        if result.get("error"):
            update_job_status(
                job_id,
                status="failed",
                error_message=result["error"],
                completed_at=datetime.now(timezone.utc),
            )
            return {"status": "failed", "error": result["error"]}

        # Update with external ID
        if result.get("prediction_id"):
            update_job_status(
                job_id,
                status="processing",
                progress=50,
                external_id=result["prediction_id"],
            )

        # Get video URL
        video_url = result.get("video_url")
        if not video_url:
            update_job_status(
                job_id,
                status="failed",
                error_message="No video URL returned",
                completed_at=datetime.now(timezone.utc),
            )
            return {"status": "failed", "error": "No video URL returned"}

        update_job_status(job_id, status="processing", progress=80, video_url=video_url)

        # Download video
        try:
            video_path = download_video(video_url, job_id)

            # Create video record
            video_id = create_video_record(
                job_id=job_id,
                file_path=video_path,
                prompt=job.prompt,
                provider=job.provider,
                model=job.model,
                generation_type=job.generation_type,
                settings_dict=job.settings or {},
            )

            update_job_status(
                job_id,
                status="completed",
                progress=100,
                video_path=video_path,
                video_id=video_id,
                completed_at=datetime.now(timezone.utc),
            )
            return {"status": "completed", "video_path": video_path, "video_id": video_id}
        except Exception as e:
            # Video generation succeeded but download failed
            # Still mark as completed with URL only
            update_job_status(
                job_id,
                status="completed",
                progress=100,
                error_message=f"Video ready but download failed: {str(e)}",
                completed_at=datetime.now(timezone.utc),
            )
            return {"status": "completed", "video_url": video_url, "download_error": str(e)}

    except Exception as e:
        error_msg = str(e)
        update_job_status(
            job_id,
            status="failed",
            error_message=error_msg,
            completed_at=datetime.now(timezone.utc),
        )

        # Retry on transient errors
        if "timeout" in error_msg.lower() or "connection" in error_msg.lower():
            raise self.retry(exc=e, countdown=60)

        return {"status": "failed", "error": error_msg}

    finally:
        db.close()


@celery_app.task(bind=True, max_retries=3)
def generate_image_to_video(self, job_id: str) -> dict:
    """
    Generate video from image using cloud provider.

    Args:
        job_id: The job ID to process

    Returns:
        dict with status and video path
    """
    # Get job from database
    SessionLocal = get_session_factory()
    db = SessionLocal()

    try:
        job = db.query(Job).filter(Job.id == job_id).first()
        if not job:
            return {"status": "failed", "error": "Job not found"}

        # Verify input image exists
        if not job.input_image_path or not os.path.exists(job.input_image_path):
            update_job_status(
                job_id,
                status="failed",
                error_message="Input image not found",
                completed_at=datetime.now(timezone.utc),
            )
            return {"status": "failed", "error": "Input image not found"}

        # Update status to processing
        update_job_status(
            job_id,
            status="processing",
            progress=10,
            started_at=datetime.now(timezone.utc),
        )

        # Initialize generator
        generator = CloudVideoGenerator()

        # Check if provider is available
        if not generator.is_available():
            update_job_status(
                job_id,
                status="failed",
                error_message="Cloud provider not configured. Set REPLICATE_API_TOKEN.",
            )
            return {"status": "failed", "error": "Provider not available"}

        # Generate video from image
        update_job_status(job_id, status="processing", progress=20)

        result = generator.generate_image_to_video(
            image_path=job.input_image_path,
            prompt=job.prompt,
            model=job.model,
            settings=job.settings,
        )

        if result.get("error"):
            update_job_status(
                job_id,
                status="failed",
                error_message=result["error"],
                completed_at=datetime.now(timezone.utc),
            )
            return {"status": "failed", "error": result["error"]}

        # Update with external ID
        if result.get("prediction_id"):
            update_job_status(
                job_id,
                status="processing",
                progress=50,
                external_id=result["prediction_id"],
            )

        # Get video URL
        video_url = result.get("video_url")
        if not video_url:
            update_job_status(
                job_id,
                status="failed",
                error_message="No video URL returned",
                completed_at=datetime.now(timezone.utc),
            )
            return {"status": "failed", "error": "No video URL returned"}

        update_job_status(job_id, status="processing", progress=80, video_url=video_url)

        # Download video
        try:
            video_path = download_video(video_url, job_id)

            # Create video record
            video_id = create_video_record(
                job_id=job_id,
                file_path=video_path,
                prompt=job.prompt,
                provider=job.provider,
                model=job.model,
                generation_type=job.generation_type,
                settings_dict=job.settings or {},
            )

            update_job_status(
                job_id,
                status="completed",
                progress=100,
                video_path=video_path,
                video_id=video_id,
                completed_at=datetime.now(timezone.utc),
            )
            return {"status": "completed", "video_path": video_path, "video_id": video_id}
        except Exception as e:
            # Video generation succeeded but download failed
            update_job_status(
                job_id,
                status="completed",
                progress=100,
                error_message=f"Video ready but download failed: {str(e)}",
                completed_at=datetime.now(timezone.utc),
            )
            return {"status": "completed", "video_url": video_url, "download_error": str(e)}

    except Exception as e:
        error_msg = str(e)
        update_job_status(
            job_id,
            status="failed",
            error_message=error_msg,
            completed_at=datetime.now(timezone.utc),
        )

        # Retry on transient errors
        if "timeout" in error_msg.lower() or "connection" in error_msg.lower():
            raise self.retry(exc=e, countdown=60)

        return {"status": "failed", "error": error_msg}

    finally:
        db.close()


@celery_app.task(bind=True, max_retries=2)
def generate_text_to_video_local(self, job_id: str) -> dict:
    """
    Generate video from text prompt using local GPU.

    Args:
        job_id: The job ID to process

    Returns:
        dict with status and video path
    """
    from app.services.local_generator import get_local_generator

    SessionLocal = get_session_factory()
    db = SessionLocal()

    try:
        job = db.query(Job).filter(Job.id == job_id).first()
        if not job:
            return {"status": "failed", "error": "Job not found"}

        # Update status to processing
        update_job_status(
            job_id,
            status="processing",
            progress=5,
            started_at=datetime.now(timezone.utc),
        )

        # Initialize local generator
        generator = get_local_generator()

        if not generator.is_available():
            update_job_status(
                job_id,
                status="failed",
                error_message="No GPU available for local generation",
            )
            return {"status": "failed", "error": "No GPU available"}

        # Get settings
        job_settings = job.settings or {}
        model_name = job.model.replace("-local", "")  # Remove -local suffix

        # Map model names
        if model_name == "stable-video-diffusion":
            model_name = "modelscope-text2video"  # SVD doesn't support text-to-video

        # Progress callback
        def progress_callback(progress: int):
            # Scale progress: 5-95%
            scaled = 5 + int(progress * 0.9)
            update_job_status(job_id, status="processing", progress=scaled)

        update_job_status(job_id, status="processing", progress=10)

        # Generate video frames
        frames = generator.generate_text_to_video(
            prompt=job.prompt,
            negative_prompt=job.negative_prompt,
            model=model_name,
            num_frames=job_settings.get("num_frames", 16),
            width=job_settings.get("width", 256),
            height=job_settings.get("height", 256),
            num_inference_steps=job_settings.get("num_inference_steps", 25),
            guidance_scale=job_settings.get("guidance_scale", 7.5),
            seed=job_settings.get("seed"),
            progress_callback=progress_callback,
        )

        # Save video
        storage_path = settings.storage_path
        os.makedirs(storage_path, exist_ok=True)
        video_path = os.path.join(storage_path, f"{job_id}.mp4")

        generator.frames_to_video(
            frames=frames,
            output_path=video_path,
            fps=job_settings.get("fps", 8),
        )

        # Create video record
        video_id = create_video_record(
            job_id=job_id,
            file_path=video_path,
            prompt=job.prompt,
            provider=job.provider,
            model=job.model,
            generation_type=job.generation_type,
            settings_dict=job_settings,
        )

        update_job_status(
            job_id,
            status="completed",
            progress=100,
            video_path=video_path,
            video_id=video_id,
            completed_at=datetime.now(timezone.utc),
        )

        # Clear GPU memory after generation
        generator.clear_gpu_memory()

        return {"status": "completed", "video_path": video_path, "video_id": video_id}

    except Exception as e:
        error_msg = str(e)
        update_job_status(
            job_id,
            status="failed",
            error_message=error_msg,
            completed_at=datetime.now(timezone.utc),
        )
        return {"status": "failed", "error": error_msg}

    finally:
        db.close()


@celery_app.task(bind=True, max_retries=2)
def generate_image_to_video_local(self, job_id: str) -> dict:
    """
    Generate video from image using local GPU (SVD).

    Args:
        job_id: The job ID to process

    Returns:
        dict with status and video path
    """
    from app.services.local_generator import get_local_generator

    SessionLocal = get_session_factory()
    db = SessionLocal()

    try:
        job = db.query(Job).filter(Job.id == job_id).first()
        if not job:
            return {"status": "failed", "error": "Job not found"}

        # Verify input image exists
        if not job.input_image_path or not os.path.exists(job.input_image_path):
            update_job_status(
                job_id,
                status="failed",
                error_message="Input image not found",
                completed_at=datetime.now(timezone.utc),
            )
            return {"status": "failed", "error": "Input image not found"}

        # Update status to processing
        update_job_status(
            job_id,
            status="processing",
            progress=5,
            started_at=datetime.now(timezone.utc),
        )

        # Initialize local generator
        generator = get_local_generator()

        if not generator.is_available():
            update_job_status(
                job_id,
                status="failed",
                error_message="No GPU available for local generation",
            )
            return {"status": "failed", "error": "No GPU available"}

        # Get settings
        job_settings = job.settings or {}

        # Progress callback
        def progress_callback(progress: int):
            scaled = 5 + int(progress * 0.9)
            update_job_status(job_id, status="processing", progress=scaled)

        update_job_status(job_id, status="processing", progress=10)

        # Generate video frames from image
        frames = generator.generate_image_to_video(
            image_path=job.input_image_path,
            num_frames=job_settings.get("num_frames", 25),
            fps=job_settings.get("fps", 7),
            motion_bucket_id=job_settings.get("motion_bucket_id", 127),
            noise_aug_strength=job_settings.get("noise_aug_strength", 0.02),
            num_inference_steps=job_settings.get("num_inference_steps", 25),
            seed=job_settings.get("seed"),
            progress_callback=progress_callback,
        )

        # Save video
        storage_path = settings.storage_path
        os.makedirs(storage_path, exist_ok=True)
        video_path = os.path.join(storage_path, f"{job_id}.mp4")

        generator.frames_to_video(
            frames=frames,
            output_path=video_path,
            fps=job_settings.get("fps", 8),
        )

        # Create video record
        video_id = create_video_record(
            job_id=job_id,
            file_path=video_path,
            prompt=job.prompt,
            provider=job.provider,
            model=job.model,
            generation_type=job.generation_type,
            settings_dict=job_settings,
        )

        update_job_status(
            job_id,
            status="completed",
            progress=100,
            video_path=video_path,
            video_id=video_id,
            completed_at=datetime.now(timezone.utc),
        )

        # Clear GPU memory
        generator.clear_gpu_memory()

        return {"status": "completed", "video_path": video_path, "video_id": video_id}

    except Exception as e:
        error_msg = str(e)
        update_job_status(
            job_id,
            status="failed",
            error_message=error_msg,
            completed_at=datetime.now(timezone.utc),
        )
        return {"status": "failed", "error": error_msg}

    finally:
        db.close()
