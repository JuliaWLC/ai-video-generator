"""Video management endpoints."""

import os
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import FileResponse, StreamingResponse
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.video import Video
from app.schemas.video import (
    VideoDeleteResponse,
    VideoDetail,
    VideoListResponse,
    VideoMetadata,
    VideoSummary,
)
from app.services.storage import get_storage_service

router = APIRouter(prefix="/api/videos", tags=["Videos"])


@router.get(
    "",
    response_model=VideoListResponse,
    summary="List all videos",
)
async def list_videos(
    page: int = Query(1, ge=1, description="Page number"),
    limit: int = Query(20, ge=1, le=100, description="Items per page"),
    model: str | None = Query(None, description="Filter by model"),
    provider: str | None = Query(None, description="Filter by provider"),
    db: Session = Depends(get_db),
) -> VideoListResponse:
    """
    List all generated videos with pagination.

    Returns a paginated list of videos sorted by creation date (newest first).
    """
    # Build query with filters
    query = db.query(Video)

    if model:
        query = query.filter(Video.model == model)
    if provider:
        query = query.filter(Video.provider == provider)

    # Get total count
    total = query.count()

    # Calculate pagination
    pages = (total + limit - 1) // limit if total > 0 else 0
    offset = (page - 1) * limit

    # Get paginated results
    videos = query.order_by(Video.created_at.desc()).offset(offset).limit(limit).all()

    # Convert to response
    storage = get_storage_service()
    video_summaries = [
        VideoSummary(
            id=video.id,
            filename=video.filename,
            file_size=video.file_size,
            duration=video.duration,
            format=video.format,
            prompt=video.prompt[:100] + "..." if video.prompt and len(video.prompt) > 100 else video.prompt,
            has_thumbnail=storage.get_thumbnail_path(video.id) is not None,
            created_at=video.created_at,
        )
        for video in videos
    ]

    return VideoListResponse(
        videos=video_summaries,
        total=total,
        page=page,
        limit=limit,
        pages=pages,
    )


@router.get(
    "/{video_id}",
    summary="Download or stream video",
    responses={
        200: {"content": {"video/mp4": {}}},
        404: {"description": "Video not found"},
    },
)
async def get_video(
    video_id: str,
    stream: bool = Query(False, description="Stream instead of download"),
    db: Session = Depends(get_db),
):
    """
    Download or stream a video file.

    Set stream=true to stream the video instead of downloading.
    """
    video = db.query(Video).filter(Video.id == video_id).first()

    if not video:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"error": "Video not found", "video_id": video_id},
        )

    # Check if file exists
    if not video.file_path or not os.path.exists(video.file_path):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"error": "Video file not found on disk", "video_id": video_id},
        )

    # Determine content type
    content_types = {
        "mp4": "video/mp4",
        "webm": "video/webm",
        "mov": "video/quicktime",
    }
    content_type = content_types.get(video.format, "video/mp4")

    if stream:
        # Streaming response
        def iterfile():
            with open(video.file_path, "rb") as f:
                while chunk := f.read(1024 * 1024):  # 1MB chunks
                    yield chunk

        return StreamingResponse(
            iterfile(),
            media_type=content_type,
            headers={
                "Content-Disposition": f"inline; filename={video.filename}",
            },
        )
    else:
        # Download response
        return FileResponse(
            video.file_path,
            media_type=content_type,
            filename=video.filename,
        )


@router.get(
    "/{video_id}/info",
    response_model=VideoMetadata,
    summary="Get video metadata",
    responses={
        404: {"description": "Video not found"},
    },
)
async def get_video_info(
    video_id: str,
    db: Session = Depends(get_db),
) -> VideoMetadata:
    """
    Get detailed metadata about a video.

    Returns file info, dimensions, duration, and generation details.
    """
    video = db.query(Video).filter(Video.id == video_id).first()

    if not video:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"error": "Video not found", "video_id": video_id},
        )

    # Calculate file size in MB
    file_size_mb = round(video.file_size / (1024 * 1024), 2)

    # Format resolution string
    resolution = None
    if video.width and video.height:
        resolution = f"{video.width}x{video.height}"

    return VideoMetadata(
        id=video.id,
        filename=video.filename,
        file_size=video.file_size,
        file_size_mb=file_size_mb,
        duration=video.duration,
        width=video.width,
        height=video.height,
        fps=video.fps,
        format=video.format,
        resolution=resolution,
        prompt=video.prompt,
        model=video.model,
        provider=video.provider,
        job_id=video.job_id,
        created_at=video.created_at,
    )


@router.get(
    "/{video_id}/thumbnail",
    summary="Get video thumbnail",
    responses={
        200: {"content": {"image/jpeg": {}}},
        404: {"description": "Thumbnail not found"},
    },
)
async def get_video_thumbnail(
    video_id: str,
    db: Session = Depends(get_db),
):
    """
    Get the thumbnail image for a video.

    Returns a JPEG image or 404 if no thumbnail exists.
    """
    video = db.query(Video).filter(Video.id == video_id).first()

    if not video:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"error": "Video not found", "video_id": video_id},
        )

    storage = get_storage_service()
    thumbnail_path = storage.get_thumbnail_path(video_id)

    if not thumbnail_path:
        # Try to generate thumbnail on the fly
        if video.file_path and os.path.exists(video.file_path):
            thumbnail_path_str = storage.generate_thumbnail(video.file_path, video_id)
            if thumbnail_path_str:
                thumbnail_path = Path(thumbnail_path_str)

    if not thumbnail_path or not thumbnail_path.exists():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"error": "Thumbnail not found", "video_id": video_id},
        )

    return FileResponse(
        thumbnail_path,
        media_type="image/jpeg",
        filename=f"{video_id}_thumb.jpg",
    )


@router.delete(
    "/{video_id}",
    response_model=VideoDeleteResponse,
    summary="Delete a video",
    responses={
        404: {"description": "Video not found"},
    },
)
async def delete_video(
    video_id: str,
    db: Session = Depends(get_db),
) -> VideoDeleteResponse:
    """
    Delete a video and its associated files.

    Removes the video file, thumbnail, and database record.
    """
    video = db.query(Video).filter(Video.id == video_id).first()

    if not video:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"error": "Video not found", "video_id": video_id},
        )

    # Delete files
    storage = get_storage_service()
    files_deleted = storage.delete_video_with_thumbnail(video_id, video.filename)

    # Delete database record
    db.delete(video)
    db.commit()

    return VideoDeleteResponse(
        id=video_id,
        status="deleted",
        message=f"Video and associated files deleted",
        files_deleted=files_deleted,
    )


@router.post(
    "/{video_id}/thumbnail",
    summary="Generate thumbnail for video",
    responses={
        200: {"description": "Thumbnail generated"},
        404: {"description": "Video not found"},
        500: {"description": "Thumbnail generation failed"},
    },
)
async def generate_video_thumbnail(
    video_id: str,
    timestamp: float = Query(0.5, ge=0, description="Time in seconds to extract frame"),
    db: Session = Depends(get_db),
) -> dict:
    """
    Generate or regenerate a thumbnail for a video.

    Extracts a frame from the specified timestamp.
    """
    video = db.query(Video).filter(Video.id == video_id).first()

    if not video:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"error": "Video not found", "video_id": video_id},
        )

    if not video.file_path or not os.path.exists(video.file_path):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"error": "Video file not found on disk", "video_id": video_id},
        )

    storage = get_storage_service()
    thumbnail_path = storage.generate_thumbnail(video.file_path, video_id, timestamp)

    if not thumbnail_path:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"error": "Failed to generate thumbnail"},
        )

    # Update video record
    video.thumbnail_path = thumbnail_path
    db.commit()

    return {
        "video_id": video_id,
        "thumbnail_path": thumbnail_path,
        "status": "generated",
    }

