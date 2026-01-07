"""Job management endpoints."""

from datetime import datetime, timezone
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.job import Job
from app.schemas.job import (
    JobDeleteResponse,
    JobDetail,
    JobListResponse,
    JobSummary,
)

router = APIRouter(prefix="/api/jobs", tags=["Jobs"])


@router.get(
    "",
    response_model=JobListResponse,
    summary="List all jobs",
)
async def list_jobs(
    page: int = Query(1, ge=1, description="Page number"),
    limit: int = Query(20, ge=1, le=100, description="Items per page"),
    status_filter: Literal["pending", "processing", "completed", "failed", "cancelled"] | None = Query(
        None, alias="status", description="Filter by status"
    ),
    provider: Literal["cloud", "local"] | None = Query(None, description="Filter by provider"),
    generation_type: Literal["text-to-video", "image-to-video"] | None = Query(
        None, description="Filter by generation type"
    ),
    model: str | None = Query(None, description="Filter by model"),
    db: Session = Depends(get_db),
) -> JobListResponse:
    """
    List all jobs with pagination and optional filters.

    Returns a paginated list of jobs sorted by creation date (newest first).
    """
    # Build query with filters
    query = db.query(Job)

    if status_filter:
        query = query.filter(Job.status == status_filter)
    if provider:
        query = query.filter(Job.provider == provider)
    if generation_type:
        query = query.filter(Job.generation_type == generation_type)
    if model:
        query = query.filter(Job.model == model)

    # Get total count
    total = query.count()

    # Calculate pagination
    pages = (total + limit - 1) // limit if total > 0 else 0
    offset = (page - 1) * limit

    # Get paginated results
    jobs = query.order_by(Job.created_at.desc()).offset(offset).limit(limit).all()

    # Convert to response
    job_summaries = [
        JobSummary(
            id=job.id,
            prompt=job.prompt[:100] + "..." if len(job.prompt) > 100 else job.prompt,
            generation_type=job.generation_type,
            provider=job.provider,
            model=job.model,
            status=job.status,
            progress=job.progress,
            created_at=job.created_at,
            completed_at=job.completed_at,
        )
        for job in jobs
    ]

    return JobListResponse(
        jobs=job_summaries,
        total=total,
        page=page,
        limit=limit,
        pages=pages,
    )


@router.get(
    "/{job_id}",
    response_model=JobDetail,
    summary="Get job details",
    responses={
        404: {"description": "Job not found"},
    },
)
async def get_job(
    job_id: str,
    db: Session = Depends(get_db),
) -> JobDetail:
    """
    Get detailed information about a specific job.

    Returns full job details including progress, settings, and output paths.
    """
    job = db.query(Job).filter(Job.id == job_id).first()

    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"error": "Job not found", "job_id": job_id},
        )

    return JobDetail(
        id=job.id,
        prompt=job.prompt,
        negative_prompt=job.negative_prompt,
        generation_type=job.generation_type,
        provider=job.provider,
        model=job.model,
        status=job.status,
        progress=job.progress,
        settings=job.settings or {},
        input_image_path=job.input_image_path,
        video_path=job.video_path,
        video_url=job.video_url,
        thumbnail_path=job.thumbnail_path,
        error_message=job.error_message,
        external_id=job.external_id,
        created_at=job.created_at,
        started_at=job.started_at,
        completed_at=job.completed_at,
    )


@router.delete(
    "/{job_id}",
    response_model=JobDeleteResponse,
    summary="Delete or cancel a job",
    responses={
        404: {"description": "Job not found"},
        409: {"description": "Cannot delete job in current state"},
    },
)
async def delete_job(
    job_id: str,
    db: Session = Depends(get_db),
) -> JobDeleteResponse:
    """
    Delete or cancel a job.

    - Pending jobs are cancelled and deleted
    - Processing jobs are cancelled (but may continue until worker checks)
    - Completed/failed jobs are deleted along with their output files
    """
    job = db.query(Job).filter(Job.id == job_id).first()

    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"error": "Job not found", "job_id": job_id},
        )

    original_status = job.status

    # Handle based on current status
    if job.status == "pending":
        # Cancel and delete pending job
        job.status = "cancelled"
        job.completed_at = datetime.now(timezone.utc)
        db.commit()

        # Delete the job record
        db.delete(job)
        db.commit()

        return JobDeleteResponse(
            id=job_id,
            status="deleted",
            message="Pending job cancelled and deleted",
        )

    elif job.status == "processing":
        # Mark as cancelled - worker will check and stop
        job.status = "cancelled"
        job.completed_at = datetime.now(timezone.utc)
        job.error_message = "Cancelled by user"
        db.commit()

        return JobDeleteResponse(
            id=job_id,
            status="cancelled",
            message="Processing job marked as cancelled. It may take a moment to stop.",
        )

    elif job.status in ["completed", "failed", "cancelled"]:
        # Delete associated files
        files_deleted = _cleanup_job_files(job)

        # Delete the job record
        db.delete(job)
        db.commit()

        return JobDeleteResponse(
            id=job_id,
            status="deleted",
            message=f"Job deleted. {files_deleted} file(s) removed.",
        )

    else:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "error": "Cannot delete job in current state",
                "status": job.status,
            },
        )


def _cleanup_job_files(job: Job) -> int:
    """Clean up files associated with a job."""
    import os

    files_deleted = 0

    # Delete video file
    if job.video_path and os.path.exists(job.video_path):
        try:
            os.remove(job.video_path)
            files_deleted += 1
        except Exception:
            pass

    # Delete thumbnail
    if job.thumbnail_path and os.path.exists(job.thumbnail_path):
        try:
            os.remove(job.thumbnail_path)
            files_deleted += 1
        except Exception:
            pass

    # Delete input image (for image-to-video jobs)
    if job.input_image_path and os.path.exists(job.input_image_path):
        try:
            os.remove(job.input_image_path)
            files_deleted += 1
        except Exception:
            pass

    return files_deleted


@router.get(
    "/{job_id}/status",
    summary="Quick status check",
    responses={
        404: {"description": "Job not found"},
    },
)
async def get_job_status(
    job_id: str,
    db: Session = Depends(get_db),
) -> dict:
    """
    Quick status check for a job.

    Returns only status and progress for efficient polling.
    """
    job = db.query(Job).filter(Job.id == job_id).first()

    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"error": "Job not found", "job_id": job_id},
        )

    return {
        "id": job.id,
        "status": job.status,
        "progress": job.progress,
        "video_url": job.video_url if job.status == "completed" else None,
        "error_message": job.error_message if job.status == "failed" else None,
    }

