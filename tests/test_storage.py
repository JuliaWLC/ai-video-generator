"""Tests for storage service."""

import io
import os
import tempfile
from pathlib import Path
from unittest.mock import patch

import pytest
from PIL import Image

from app.services.storage import StorageService


@pytest.fixture
def temp_storage():
    """Create a temporary storage directory."""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield tmpdir


@pytest.fixture
def storage_service(temp_storage):
    """Create a storage service with temp directory."""
    with patch("app.services.storage.get_settings") as mock_settings:
        mock_settings.return_value.storage_path = temp_storage
        service = StorageService()
        yield service


def create_test_image(width: int = 512, height: int = 512, format: str = "PNG") -> io.BytesIO:
    """Create a test image in memory."""
    img = Image.new("RGB", (width, height), color="blue")
    buffer = io.BytesIO()
    img.save(buffer, format=format)
    buffer.seek(0)
    return buffer


class TestStorageServiceInit:
    """Test storage service initialization."""

    def test_creates_directories(self, storage_service, temp_storage):
        """Should create required directories."""
        assert Path(temp_storage).exists()
        assert (Path(temp_storage) / "images").exists()
        assert (Path(temp_storage) / "videos").exists()
        assert (Path(temp_storage) / "thumbnails").exists()


class TestSaveUploadedImage:
    """Test image upload functionality."""

    def test_save_valid_png(self, storage_service):
        """Should save a valid PNG image."""
        image = create_test_image(format="PNG")

        result = storage_service.save_uploaded_image(
            file=image,
            filename="test.png",
            job_id="test-job-123",
        )

        assert result["filename"] == "test-job-123.png"
        assert result["format"] == "png"
        assert result["width"] == 512
        assert result["height"] == 512
        assert os.path.exists(result["file_path"])

    def test_save_valid_jpeg(self, storage_service):
        """Should save a valid JPEG image."""
        image = create_test_image(format="JPEG")

        result = storage_service.save_uploaded_image(
            file=image,
            filename="test.jpg",
            job_id="test-job-456",
        )

        assert result["filename"] == "test-job-456.jpg"
        assert result["format"] == "jpeg"

    def test_save_valid_webp(self, storage_service):
        """Should save a valid WebP image."""
        image = create_test_image(format="WEBP")

        result = storage_service.save_uploaded_image(
            file=image,
            filename="test.webp",
        )

        assert result["format"] == "webp"

    def test_reject_unsupported_format(self, storage_service):
        """Should reject unsupported formats."""
        fake_file = io.BytesIO(b"not an image")

        with pytest.raises(ValueError) as exc_info:
            storage_service.save_uploaded_image(
                file=fake_file,
                filename="test.pdf",
            )

        assert "Unsupported image format" in str(exc_info.value)

    def test_generates_uuid_filename(self, storage_service):
        """Should generate UUID filename when no job_id provided."""
        image = create_test_image()

        result = storage_service.save_uploaded_image(
            file=image,
            filename="test.png",
        )

        # Filename should be a UUID
        name_without_ext = result["filename"].rsplit(".", 1)[0]
        assert len(name_without_ext) == 36  # UUID length


class TestImageValidation:
    """Test image validation."""

    def test_reject_too_large_dimensions(self, storage_service):
        """Should reject images with dimensions too large."""
        # Create a very large image (just metadata, not actual pixels)
        image = create_test_image(width=5000, height=5000)

        with pytest.raises(ValueError) as exc_info:
            storage_service.save_uploaded_image(
                file=image,
                filename="large.png",
            )

        assert "dimensions too large" in str(exc_info.value)

    def test_accept_max_dimensions(self, storage_service):
        """Should accept images at max dimensions."""
        image = create_test_image(width=4096, height=4096)

        result = storage_service.save_uploaded_image(
            file=image,
            filename="max.png",
        )

        assert result["width"] == 4096
        assert result["height"] == 4096

    def test_reject_invalid_image_data(self, storage_service):
        """Should reject files that aren't valid images."""
        fake_image = io.BytesIO(b"this is not an image file at all")

        with pytest.raises(ValueError) as exc_info:
            storage_service.save_uploaded_image(
                file=fake_image,
                filename="fake.png",
            )

        assert "not a valid image" in str(exc_info.value).lower() or "Invalid" in str(exc_info.value)


class TestFilePaths:
    """Test file path operations."""

    def test_get_image_path_exists(self, storage_service):
        """Should return path for existing image."""
        image = create_test_image()
        result = storage_service.save_uploaded_image(
            file=image,
            filename="exists.png",
            job_id="exists-job",
        )

        path = storage_service.get_image_path("exists-job.png")
        assert path is not None
        assert path.exists()

    def test_get_image_path_not_exists(self, storage_service):
        """Should return None for non-existent image."""
        path = storage_service.get_image_path("nonexistent.png")
        assert path is None

    def test_get_video_path_not_exists(self, storage_service):
        """Should return None for non-existent video."""
        path = storage_service.get_video_path("nonexistent.mp4")
        assert path is None


class TestDeleteOperations:
    """Test file deletion operations."""

    def test_delete_image(self, storage_service):
        """Should delete an existing image."""
        image = create_test_image()
        result = storage_service.save_uploaded_image(
            file=image,
            filename="to_delete.png",
            job_id="delete-job",
        )

        # Verify it exists
        assert os.path.exists(result["file_path"])

        # Delete it
        deleted = storage_service.delete_image("delete-job.png")
        assert deleted is True

        # Verify it's gone
        assert not os.path.exists(result["file_path"])

    def test_delete_nonexistent_image(self, storage_service):
        """Should return False for non-existent image."""
        deleted = storage_service.delete_image("nonexistent.png")
        assert deleted is False

