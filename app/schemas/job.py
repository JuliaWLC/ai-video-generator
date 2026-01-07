"""Schemas for job management endpoints."""

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field


class JobSettings(BaseModel):
    """Job generation settings."""

    duration: int | None = None
    width: int | None = None
    height: int | None = None
    fps: int | None = None
    num_frames: int | None = None
    num_inference_steps: int | None = None
    guidance_scale: float | None = None
    motion_bucket_id: int | None = None
    noise_aug_strength: float | None = None
    seed: int | None = None


class JobDetail(BaseModel):
    """Detailed job information."""

    id: str = Field(..., description="Unique job identifier")
    prompt: str = Field(..., description="Generation prompt")
    negative_prompt: str | None = Field(None, description="Negative prompt")
    generation_type: str = Field(..., description="text-to-video or image-to-video")
    provider: str = Field(..., description="cloud or local")
    model: str = Field(..., description="Model used for generation")
    status: str = Field(..., description="Job status")
    progress: int = Field(ge=0, le=100, description="Progress percentage")
    settings: dict[str, Any] = Field(default_factory=dict, description="Generation settings")
    input_image_path: str | None = Field(None, description="Path to input image")
    video_path: str | None = Field(None, description="Path to generated video")
    video_url: str | None = Field(None, description="URL to generated video")
    thumbnail_path: str | None = Field(None, description="Path to video thumbnail")
    error_message: str | None = Field(None, description="Error message if failed")
    external_id: str | None = Field(None, description="External service ID")
    created_at: datetime = Field(..., description="Creation timestamp")
    started_at: datetime | None = Field(None, description="Processing start time")
    completed_at: datetime | None = Field(None, description="Completion time")


class JobSummary(BaseModel):
    """Summary job information for list views."""

    id: str
    prompt: str
    generation_type: str
    provider: str
    model: str
    status: str
    progress: int
    created_at: datetime
    completed_at: datetime | None = None


class JobListResponse(BaseModel):
    """Response for job list endpoint."""

    jobs: list[JobSummary]
    total: int = Field(..., description="Total number of jobs matching filters")
    page: int = Field(..., ge=1, description="Current page number")
    limit: int = Field(..., ge=1, le=100, description="Items per page")
    pages: int = Field(..., ge=0, description="Total number of pages")


class JobDeleteResponse(BaseModel):
    """Response for job deletion."""

    id: str
    status: str
    message: str


class JobFilters(BaseModel):
    """Filters for job list endpoint."""

    status: Literal["pending", "processing", "completed", "failed", "cancelled"] | None = None
    provider: Literal["cloud", "local"] | None = None
    generation_type: Literal["text-to-video", "image-to-video"] | None = None
    model: str | None = None

