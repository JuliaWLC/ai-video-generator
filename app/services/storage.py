"""Storage service for files (images and videos)."""

import os
import shutil
import uuid
from pathlib import Path
from typing import BinaryIO

from PIL import Image

from app.config import get_settings

# Supported image formats
SUPPORTED_IMAGE_FORMATS = {"png", "jpg", "jpeg", "webp", "gif"}
SUPPORTED_VIDEO_FORMATS = {"mp4", "webm", "mov"}

# Max image dimensions
MAX_IMAGE_WIDTH = 4096
MAX_IMAGE_HEIGHT = 4096
MAX_IMAGE_SIZE_MB = 20


class StorageService:
    """Service for managing file storage."""

    def __init__(self):
        """Initialize storage service."""
        self.settings = get_settings()
        self.base_path = Path(self.settings.storage_path)
        self.images_path = self.base_path / "images"
        self.videos_path = self.base_path / "videos"
        self.thumbnails_path = self.base_path / "thumbnails"

        # Create directories if they don't exist
        self._ensure_directories()

    def _ensure_directories(self) -> None:
        """Ensure storage directories exist."""
        self.base_path.mkdir(parents=True, exist_ok=True)
        self.images_path.mkdir(exist_ok=True)
        self.videos_path.mkdir(exist_ok=True)
        self.thumbnails_path.mkdir(exist_ok=True)

    def save_uploaded_image(
        self,
        file: BinaryIO,
        filename: str,
        job_id: str | None = None,
    ) -> dict:
        """
        Save an uploaded image file.

        Args:
            file: File-like object with image data
            filename: Original filename
            job_id: Optional job ID to use as filename prefix

        Returns:
            dict with file_path, dimensions, format info
        """
        # Validate extension
        ext = self._get_extension(filename).lower()
        if ext not in SUPPORTED_IMAGE_FORMATS:
            raise ValueError(
                f"Unsupported image format: {ext}. "
                f"Supported: {', '.join(SUPPORTED_IMAGE_FORMATS)}"
            )

        # Generate unique filename
        unique_id = job_id or str(uuid.uuid4())
        new_filename = f"{unique_id}.{ext}"
        file_path = self.images_path / new_filename

        # Save file temporarily to validate
        temp_path = self.images_path / f"temp_{new_filename}"
        try:
            # Write to temp file
            with open(temp_path, "wb") as f:
                shutil.copyfileobj(file, f)

            # Validate and get image info
            image_info = self._validate_image(temp_path)

            # Move to final location
            shutil.move(str(temp_path), str(file_path))

            return {
                "file_path": str(file_path),
                "filename": new_filename,
                "format": image_info["format"],
                "width": image_info["width"],
                "height": image_info["height"],
                "size_bytes": image_info["size_bytes"],
            }

        except Exception as e:
            # Clean up temp file on error
            if temp_path.exists():
                temp_path.unlink()
            raise e

    def _validate_image(self, file_path: Path) -> dict:
        """
        Validate an image file.

        Args:
            file_path: Path to the image file

        Returns:
            dict with image info (format, dimensions, size)

        Raises:
            ValueError: If image is invalid or too large
        """
        # Check file size
        size_bytes = file_path.stat().st_size
        size_mb = size_bytes / (1024 * 1024)

        if size_mb > MAX_IMAGE_SIZE_MB:
            raise ValueError(
                f"Image too large: {size_mb:.1f}MB. "
                f"Maximum: {MAX_IMAGE_SIZE_MB}MB"
            )

        # Open and validate with PIL
        try:
            with Image.open(file_path) as img:
                width, height = img.size
                format_name = img.format or "unknown"

                # Check dimensions
                if width > MAX_IMAGE_WIDTH or height > MAX_IMAGE_HEIGHT:
                    raise ValueError(
                        f"Image dimensions too large: {width}x{height}. "
                        f"Maximum: {MAX_IMAGE_WIDTH}x{MAX_IMAGE_HEIGHT}"
                    )

                # Verify it's a real image by loading it
                img.verify()

                return {
                    "format": format_name.lower(),
                    "width": width,
                    "height": height,
                    "size_bytes": size_bytes,
                }

        except Image.UnidentifiedImageError:
            raise ValueError("File is not a valid image")
        except Exception as e:
            if "too large" in str(e) or "dimensions" in str(e):
                raise
            raise ValueError(f"Invalid image file: {str(e)}")

    def get_image_path(self, filename: str) -> Path | None:
        """Get full path to an image file."""
        file_path = self.images_path / filename
        return file_path if file_path.exists() else None

    def get_video_path(self, filename: str) -> Path | None:
        """Get full path to a video file."""
        file_path = self.videos_path / filename
        return file_path if file_path.exists() else None

    def delete_image(self, filename: str) -> bool:
        """Delete an image file."""
        file_path = self.images_path / filename
        if file_path.exists():
            file_path.unlink()
            return True
        return False

    def delete_video(self, filename: str) -> bool:
        """Delete a video file."""
        file_path = self.videos_path / filename
        if file_path.exists():
            file_path.unlink()
            return True
        return False

    def _get_extension(self, filename: str) -> str:
        """Get file extension from filename."""
        if "." in filename:
            return filename.rsplit(".", 1)[-1]
        return ""

    def list_videos(self) -> list[dict]:
        """List all video files in storage."""
        videos = []
        for file_path in self.videos_path.iterdir():
            if file_path.is_file() and self._get_extension(file_path.name) in SUPPORTED_VIDEO_FORMATS:
                stat = file_path.stat()
                videos.append({
                    "filename": file_path.name,
                    "file_path": str(file_path),
                    "size_bytes": stat.st_size,
                    "created_at": stat.st_ctime,
                })
        return sorted(videos, key=lambda x: x["created_at"], reverse=True)

    def get_video_info(self, file_path: str | Path) -> dict:
        """
        Get video file information.

        Args:
            file_path: Path to the video file

        Returns:
            dict with video metadata
        """
        file_path = Path(file_path)
        if not file_path.exists():
            raise FileNotFoundError(f"Video not found: {file_path}")

        stat = file_path.stat()
        info = {
            "filename": file_path.name,
            "file_path": str(file_path),
            "file_size": stat.st_size,
            "format": self._get_extension(file_path.name),
            "duration": None,
            "width": None,
            "height": None,
            "fps": None,
        }

        # Try to get video metadata using ffprobe
        try:
            import subprocess
            import json

            result = subprocess.run(
                [
                    "ffprobe",
                    "-v", "quiet",
                    "-print_format", "json",
                    "-show_format",
                    "-show_streams",
                    str(file_path),
                ],
                capture_output=True,
                text=True,
                timeout=30,
            )

            if result.returncode == 0:
                data = json.loads(result.stdout)

                # Get format info
                if "format" in data:
                    duration = data["format"].get("duration")
                    if duration:
                        info["duration"] = float(duration)

                # Get video stream info
                for stream in data.get("streams", []):
                    if stream.get("codec_type") == "video":
                        info["width"] = stream.get("width")
                        info["height"] = stream.get("height")

                        # Calculate FPS from frame rate
                        fps_str = stream.get("r_frame_rate", "0/1")
                        if "/" in fps_str:
                            num, den = fps_str.split("/")
                            if int(den) > 0:
                                info["fps"] = round(int(num) / int(den))
                        break

        except Exception:
            # ffprobe not available or failed, return basic info
            pass

        return info

    def generate_thumbnail(
        self,
        video_path: str | Path,
        video_id: str,
        timestamp: float = 0.5,
    ) -> str | None:
        """
        Generate a thumbnail from a video.

        Args:
            video_path: Path to the video file
            video_id: Video ID for naming the thumbnail
            timestamp: Time in seconds to extract frame (default: 0.5s)

        Returns:
            Path to thumbnail or None if generation failed
        """
        video_path = Path(video_path)
        if not video_path.exists():
            return None

        thumbnail_filename = f"{video_id}.jpg"
        thumbnail_path = self.thumbnails_path / thumbnail_filename

        try:
            import subprocess

            # Use ffmpeg to extract a frame
            result = subprocess.run(
                [
                    "ffmpeg",
                    "-y",  # Overwrite output
                    "-i", str(video_path),
                    "-ss", str(timestamp),
                    "-vframes", "1",
                    "-q:v", "2",  # High quality
                    "-vf", "scale=320:-1",  # Scale to 320px width
                    str(thumbnail_path),
                ],
                capture_output=True,
                timeout=30,
            )

            if result.returncode == 0 and thumbnail_path.exists():
                return str(thumbnail_path)

        except Exception:
            pass

        return None

    def get_thumbnail_path(self, video_id: str) -> Path | None:
        """Get path to thumbnail for a video."""
        thumbnail_path = self.thumbnails_path / f"{video_id}.jpg"
        return thumbnail_path if thumbnail_path.exists() else None

    def delete_thumbnail(self, video_id: str) -> bool:
        """Delete a thumbnail file."""
        thumbnail_path = self.thumbnails_path / f"{video_id}.jpg"
        if thumbnail_path.exists():
            thumbnail_path.unlink()
            return True
        return False

    def delete_video_with_thumbnail(self, video_id: str, video_filename: str) -> int:
        """
        Delete a video and its thumbnail.

        Returns:
            Number of files deleted
        """
        deleted = 0

        # Delete video
        if self.delete_video(video_filename):
            deleted += 1

        # Delete thumbnail
        if self.delete_thumbnail(video_id):
            deleted += 1

        return deleted


# Singleton instance
_storage_service: StorageService | None = None


def get_storage_service() -> StorageService:
    """Get storage service singleton."""
    global _storage_service
    if _storage_service is None:
        _storage_service = StorageService()
    return _storage_service

