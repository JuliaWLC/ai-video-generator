"""Schemas for video management endpoints."""

from datetime import datetime

from pydantic import BaseModel, Field


class VideoDetail(BaseModel):
    """Detailed video information."""

    id: str = Field(..., description="Unique video identifier")
    job_id: str | None = Field(None, description="Associated job ID")
    filename: str = Field(..., description="Video filename")
    file_size: int = Field(..., description="File size in bytes")
    duration: float | None = Field(None, description="Duration in seconds")
    width: int | None = Field(None, description="Video width")
    height: int | None = Field(None, description="Video height")
    fps: int | None = Field(None, description="Frames per second")
    format: str = Field(..., description="Video format")
    prompt: str | None = Field(None, description="Generation prompt")
    model: str | None = Field(None, description="Model used")
    provider: str | None = Field(None, description="Provider used")
    has_thumbnail: bool = Field(..., description="Whether thumbnail exists")
    created_at: datetime = Field(..., description="Creation timestamp")


class VideoSummary(BaseModel):
    """Summary video information for list views."""

    id: str
    filename: str
    file_size: int
    duration: float | None = None
    format: str
    prompt: str | None = None
    has_thumbnail: bool
    created_at: datetime


class VideoListResponse(BaseModel):
    """Response for video list endpoint."""

    videos: list[VideoSummary]
    total: int = Field(..., description="Total number of videos")
    page: int = Field(..., ge=1, description="Current page number")
    limit: int = Field(..., ge=1, le=100, description="Items per page")
    pages: int = Field(..., ge=0, description="Total number of pages")


class VideoDeleteResponse(BaseModel):
    """Response for video deletion."""

    id: str
    status: str
    message: str
    files_deleted: int = Field(..., description="Number of files deleted")


class VideoMetadata(BaseModel):
    """Video metadata for info endpoint."""

    id: str
    filename: str
    file_size: int
    file_size_mb: float
    duration: float | None = None
    width: int | None = None
    height: int | None = None
    fps: int | None = None
    format: str
    resolution: str | None = None
    prompt: str | None = None
    model: str | None = None
    provider: str | None = None
    job_id: str | None = None
    created_at: datetime

