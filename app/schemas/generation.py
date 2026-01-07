"""Schemas for video generation requests and responses."""

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field


class TextToVideoRequest(BaseModel):
    """Request schema for text-to-video generation."""

    prompt: str = Field(
        ...,
        min_length=1,
        max_length=2000,
        description="Text prompt describing the video to generate",
        examples=["A cat playing piano in a jazz club, cinematic lighting"],
    )
    negative_prompt: str | None = Field(
        default=None,
        max_length=1000,
        description="Things to avoid in the video",
        examples=["blurry, low quality, distorted"],
    )
    provider: Literal["cloud", "local"] = Field(
        default="cloud",
        description="Provider to use for generation",
    )
    model: str = Field(
        default="stable-video-diffusion",
        description="Model to use for generation",
    )
    duration: int = Field(
        default=4,
        ge=1,
        le=10,
        description="Video duration in seconds",
    )
    width: int = Field(
        default=1024,
        ge=256,
        le=1920,
        description="Video width in pixels",
    )
    height: int = Field(
        default=576,
        ge=256,
        le=1080,
        description="Video height in pixels",
    )
    fps: int = Field(
        default=8,
        ge=4,
        le=30,
        description="Frames per second",
    )
    num_frames: int = Field(
        default=25,
        ge=8,
        le=100,
        description="Number of frames to generate",
    )
    num_inference_steps: int = Field(
        default=25,
        ge=10,
        le=100,
        description="Number of denoising steps",
    )
    guidance_scale: float = Field(
        default=7.5,
        ge=1.0,
        le=20.0,
        description="Guidance scale for generation",
    )
    seed: int | None = Field(
        default=None,
        description="Random seed for reproducibility",
    )


class ImageToVideoRequest(BaseModel):
    """Request schema for image-to-video generation (form fields only, not the image)."""

    prompt: str | None = Field(
        default=None,
        max_length=2000,
        description="Optional text prompt to guide the animation",
        examples=["The cat starts walking towards the camera"],
    )
    negative_prompt: str | None = Field(
        default=None,
        max_length=1000,
        description="Things to avoid in the video",
    )
    provider: Literal["cloud", "local"] = Field(
        default="cloud",
        description="Provider to use for generation",
    )
    model: str = Field(
        default="stable-video-diffusion",
        description="Model to use for generation",
    )
    fps: int = Field(
        default=8,
        ge=4,
        le=30,
        description="Frames per second",
    )
    num_frames: int = Field(
        default=25,
        ge=8,
        le=100,
        description="Number of frames to generate",
    )
    motion_bucket_id: int = Field(
        default=127,
        ge=1,
        le=255,
        description="Motion intensity (higher = more motion)",
    )
    noise_aug_strength: float = Field(
        default=0.02,
        ge=0.0,
        le=1.0,
        description="Noise augmentation strength",
    )
    num_inference_steps: int = Field(
        default=25,
        ge=10,
        le=100,
        description="Number of denoising steps",
    )
    seed: int | None = Field(
        default=None,
        description="Random seed for reproducibility",
    )


class JobResponse(BaseModel):
    """Response schema for job creation."""

    job_id: str = Field(..., description="Unique job identifier")
    status: str = Field(..., description="Current job status")
    provider: str = Field(..., description="Provider being used")
    model: str = Field(..., description="Model being used")
    generation_type: str = Field(..., description="Type of generation")
    created_at: datetime = Field(..., description="Job creation timestamp")
    message: str | None = Field(default=None, description="Additional message")


class JobStatusResponse(BaseModel):
    """Response schema for job status check."""

    job_id: str
    status: str
    progress: int = Field(ge=0, le=100, description="Progress percentage")
    provider: str
    model: str
    generation_type: str
    prompt: str
    negative_prompt: str | None = None
    settings: dict[str, Any] = Field(default_factory=dict)
    video_url: str | None = None
    video_path: str | None = None
    thumbnail_path: str | None = None
    error_message: str | None = None
    external_id: str | None = None
    created_at: datetime
    started_at: datetime | None = None
    completed_at: datetime | None = None


class GenerationError(BaseModel):
    """Error response for generation failures."""

    error: str
    detail: str | None = None
    job_id: str | None = None


class ImageUploadInfo(BaseModel):
    """Information about an uploaded image."""

    file_path: str
    filename: str
    format: str
    width: int
    height: int
    size_bytes: int
