"""Job model for tracking video generation jobs."""

import uuid
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import JSON, DateTime, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


def generate_uuid() -> str:
    """Generate a new UUID string."""
    return str(uuid.uuid4())


def utc_now() -> datetime:
    """Get current UTC datetime."""
    return datetime.now(timezone.utc)


class Job(Base):
    """Video generation job model."""

    __tablename__ = "jobs"

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=generate_uuid,
    )
    prompt: Mapped[str] = mapped_column(Text, nullable=False)
    negative_prompt: Mapped[str | None] = mapped_column(Text, nullable=True)

    generation_type: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="text-to-video",
    )  # text-to-video or image-to-video

    provider: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="cloud",
    )  # cloud or local

    model: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        default="stable-video-diffusion",
    )

    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="pending",
        index=True,
    )  # pending, processing, completed, failed, cancelled

    settings: Mapped[dict[str, Any]] = mapped_column(
        JSON,
        nullable=False,
        default=dict,
    )

    input_image_path: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Output
    video_path: Mapped[str | None] = mapped_column(Text, nullable=True)
    video_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    thumbnail_path: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Error handling
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Progress tracking
    progress: Mapped[int] = mapped_column(Integer, default=0)

    # External reference (e.g., Replicate prediction ID)
    external_id: Mapped[str | None] = mapped_column(String(255), nullable=True)

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False,
    )
    started_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    def to_dict(self) -> dict[str, Any]:
        """Convert job to dictionary."""
        return {
            "id": self.id,
            "prompt": self.prompt,
            "negative_prompt": self.negative_prompt,
            "generation_type": self.generation_type,
            "provider": self.provider,
            "model": self.model,
            "status": self.status,
            "settings": self.settings,
            "input_image_path": self.input_image_path,
            "video_path": self.video_path,
            "video_url": self.video_url,
            "thumbnail_path": self.thumbnail_path,
            "error_message": self.error_message,
            "progress": self.progress,
            "external_id": self.external_id,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
        }

    def __repr__(self) -> str:
        return f"<Job {self.id} [{self.status}] {self.generation_type}>"

