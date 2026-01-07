"""Tests for image-to-video generation endpoint."""

import io
from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient
from PIL import Image


def create_test_image(width: int = 512, height: int = 512, format: str = "PNG") -> io.BytesIO:
    """Create a test image in memory."""
    img = Image.new("RGB", (width, height), color="red")
    buffer = io.BytesIO()
    img.save(buffer, format=format)
    buffer.seek(0)
    return buffer


class TestImageToVideoEndpoint:
    """Test suite for POST /api/generate/image-to-video endpoint."""

    @patch("app.routers.generate.generate_image_to_video")
    @patch("app.routers.generate.get_storage_service")
    def test_create_job_returns_202(self, mock_storage, mock_task, client: TestClient):
        """Creating a job should return 202 Accepted."""
        mock_task.delay = MagicMock()
        mock_storage.return_value.save_uploaded_image.return_value = {
            "file_path": "/storage/images/test.png",
            "filename": "test.png",
            "format": "png",
            "width": 512,
            "height": 512,
            "size_bytes": 1024,
        }

        image = create_test_image()
        response = client.post(
            "/api/generate/image-to-video",
            files={"image": ("test.png", image, "image/png")},
        )

        assert response.status_code == 202

    @patch("app.routers.generate.generate_image_to_video")
    @patch("app.routers.generate.get_storage_service")
    def test_create_job_returns_job_id(self, mock_storage, mock_task, client: TestClient):
        """Response should include a job ID."""
        mock_task.delay = MagicMock()
        mock_storage.return_value.save_uploaded_image.return_value = {
            "file_path": "/storage/images/test.png",
            "filename": "test.png",
            "format": "png",
            "width": 512,
            "height": 512,
            "size_bytes": 1024,
        }

        image = create_test_image()
        response = client.post(
            "/api/generate/image-to-video",
            files={"image": ("test.png", image, "image/png")},
        )

        data = response.json()
        assert "job_id" in data
        assert len(data["job_id"]) == 36  # UUID length

    @patch("app.routers.generate.generate_image_to_video")
    @patch("app.routers.generate.get_storage_service")
    def test_create_job_generation_type(self, mock_storage, mock_task, client: TestClient):
        """Response should have image-to-video generation type."""
        mock_task.delay = MagicMock()
        mock_storage.return_value.save_uploaded_image.return_value = {
            "file_path": "/storage/images/test.png",
            "filename": "test.png",
            "format": "png",
            "width": 512,
            "height": 512,
            "size_bytes": 1024,
        }

        image = create_test_image()
        response = client.post(
            "/api/generate/image-to-video",
            files={"image": ("test.png", image, "image/png")},
        )

        data = response.json()
        assert data["generation_type"] == "image-to-video"

    @patch("app.routers.generate.generate_image_to_video")
    @patch("app.routers.generate.get_storage_service")
    def test_create_job_with_prompt(self, mock_storage, mock_task, client: TestClient):
        """Should accept optional prompt."""
        mock_task.delay = MagicMock()
        mock_storage.return_value.save_uploaded_image.return_value = {
            "file_path": "/storage/images/test.png",
            "filename": "test.png",
            "format": "png",
            "width": 512,
            "height": 512,
            "size_bytes": 1024,
        }

        image = create_test_image()
        response = client.post(
            "/api/generate/image-to-video",
            files={"image": ("test.png", image, "image/png")},
            data={"prompt": "The cat starts walking"},
        )

        assert response.status_code == 202

    @patch("app.routers.generate.generate_image_to_video")
    @patch("app.routers.generate.get_storage_service")
    def test_create_job_with_settings(self, mock_storage, mock_task, client: TestClient):
        """Should accept generation settings."""
        mock_task.delay = MagicMock()
        mock_storage.return_value.save_uploaded_image.return_value = {
            "file_path": "/storage/images/test.png",
            "filename": "test.png",
            "format": "png",
            "width": 512,
            "height": 512,
            "size_bytes": 1024,
        }

        image = create_test_image()
        response = client.post(
            "/api/generate/image-to-video",
            files={"image": ("test.png", image, "image/png")},
            data={
                "fps": 12,
                "num_frames": 30,
                "motion_bucket_id": 180,
            },
        )

        assert response.status_code == 202

    @patch("app.routers.generate.generate_image_to_video")
    @patch("app.routers.generate.get_storage_service")
    def test_create_job_queues_task(self, mock_storage, mock_task, client: TestClient):
        """Job creation should queue a Celery task."""
        mock_task.delay = MagicMock()
        mock_storage.return_value.save_uploaded_image.return_value = {
            "file_path": "/storage/images/test.png",
            "filename": "test.png",
            "format": "png",
            "width": 512,
            "height": 512,
            "size_bytes": 1024,
        }

        image = create_test_image()
        response = client.post(
            "/api/generate/image-to-video",
            files={"image": ("test.png", image, "image/png")},
        )

        assert response.status_code == 202
        mock_task.delay.assert_called_once()


class TestImageToVideoValidation:
    """Test input validation for image-to-video endpoint."""

    def test_missing_image_fails(self, client: TestClient):
        """Request without image should fail."""
        response = client.post("/api/generate/image-to-video")

        assert response.status_code == 422

    @patch("app.routers.generate.get_storage_service")
    def test_unsupported_format_fails(self, mock_storage, client: TestClient):
        """Unsupported image format should fail."""
        # Create a fake file with unsupported extension
        fake_file = io.BytesIO(b"not an image")
        response = client.post(
            "/api/generate/image-to-video",
            files={"image": ("test.pdf", fake_file, "application/pdf")},
        )

        assert response.status_code == 400

    @patch("app.routers.generate.generate_image_to_video")
    @patch("app.routers.generate.get_storage_service")
    def test_invalid_provider_fails(self, mock_storage, mock_task, client: TestClient):
        """Invalid provider should fail."""
        mock_storage.return_value.save_uploaded_image.return_value = {
            "file_path": "/storage/images/test.png",
            "filename": "test.png",
            "format": "png",
            "width": 512,
            "height": 512,
            "size_bytes": 1024,
        }

        image = create_test_image()
        response = client.post(
            "/api/generate/image-to-video",
            files={"image": ("test.png", image, "image/png")},
            data={"provider": "invalid"},
        )

        assert response.status_code == 400

    @patch("app.routers.generate.generate_image_to_video")
    @patch("app.routers.generate.get_storage_service")
    def test_invalid_model_fails(self, mock_storage, mock_task, client: TestClient):
        """Invalid model should fail."""
        mock_storage.return_value.save_uploaded_image.return_value = {
            "file_path": "/storage/images/test.png",
            "filename": "test.png",
            "format": "png",
            "width": 512,
            "height": 512,
            "size_bytes": 1024,
        }

        image = create_test_image()
        response = client.post(
            "/api/generate/image-to-video",
            files={"image": ("test.png", image, "image/png")},
            data={"model": "invalid-model"},
        )

        assert response.status_code == 400

    @patch("app.routers.generate.generate_image_to_video")
    @patch("app.routers.generate.get_storage_service")
    def test_fps_bounds(self, mock_storage, mock_task, client: TestClient):
        """FPS must be within bounds."""
        mock_storage.return_value.save_uploaded_image.return_value = {
            "file_path": "/storage/images/test.png",
            "filename": "test.png",
            "format": "png",
            "width": 512,
            "height": 512,
            "size_bytes": 1024,
        }

        image = create_test_image()

        # Too high
        response = client.post(
            "/api/generate/image-to-video",
            files={"image": ("test.png", image, "image/png")},
            data={"fps": 100},
        )
        assert response.status_code == 422

        # Too low
        image.seek(0)
        response = client.post(
            "/api/generate/image-to-video",
            files={"image": ("test.png", image, "image/png")},
            data={"fps": 1},
        )
        assert response.status_code == 422


class TestImageToVideoProviderAvailability:
    """Test provider availability checks."""

    def test_cloud_unavailable_returns_503(self, client_no_cloud: TestClient):
        """Request to cloud when unavailable should return 503."""
        image = create_test_image()
        response = client_no_cloud.post(
            "/api/generate/image-to-video",
            files={"image": ("test.png", image, "image/png")},
            data={"provider": "cloud"},
        )

        assert response.status_code == 503

    @patch("app.routers.generate.generate_image_to_video_local")
    @patch("app.routers.generate.get_storage_service")
    def test_local_provider_accepted(self, mock_storage, mock_task, client: TestClient):
        """Local provider requests should be accepted."""
        mock_task.delay = MagicMock()
        mock_storage.return_value.save_uploaded_image.return_value = {
            "file_path": "/storage/images/test.png",
            "filename": "test.png",
            "format": "png",
            "width": 512,
            "height": 512,
            "size_bytes": 1024,
        }

        image = create_test_image()
        response = client.post(
            "/api/generate/image-to-video",
            files={"image": ("test.png", image, "image/png")},
            data={
                "provider": "local",
                "model": "stable-video-diffusion-local",
            },
        )

        assert response.status_code == 202
        data = response.json()
        assert data["message"] == "Job queued for local GPU processing"
        mock_task.delay.assert_called_once()


class TestImageFormats:
    """Test different image format handling."""

    @patch("app.routers.generate.generate_image_to_video")
    @patch("app.routers.generate.get_storage_service")
    def test_png_accepted(self, mock_storage, mock_task, client: TestClient):
        """PNG images should be accepted."""
        mock_task.delay = MagicMock()
        mock_storage.return_value.save_uploaded_image.return_value = {
            "file_path": "/storage/images/test.png",
            "filename": "test.png",
            "format": "png",
            "width": 512,
            "height": 512,
            "size_bytes": 1024,
        }

        image = create_test_image(format="PNG")
        response = client.post(
            "/api/generate/image-to-video",
            files={"image": ("test.png", image, "image/png")},
        )

        assert response.status_code == 202

    @patch("app.routers.generate.generate_image_to_video")
    @patch("app.routers.generate.get_storage_service")
    def test_jpeg_accepted(self, mock_storage, mock_task, client: TestClient):
        """JPEG images should be accepted."""
        mock_task.delay = MagicMock()
        mock_storage.return_value.save_uploaded_image.return_value = {
            "file_path": "/storage/images/test.jpg",
            "filename": "test.jpg",
            "format": "jpeg",
            "width": 512,
            "height": 512,
            "size_bytes": 1024,
        }

        image = create_test_image(format="JPEG")
        response = client.post(
            "/api/generate/image-to-video",
            files={"image": ("test.jpg", image, "image/jpeg")},
        )

        assert response.status_code == 202

    @patch("app.routers.generate.generate_image_to_video")
    @patch("app.routers.generate.get_storage_service")
    def test_webp_accepted(self, mock_storage, mock_task, client: TestClient):
        """WebP images should be accepted."""
        mock_task.delay = MagicMock()
        mock_storage.return_value.save_uploaded_image.return_value = {
            "file_path": "/storage/images/test.webp",
            "filename": "test.webp",
            "format": "webp",
            "width": 512,
            "height": 512,
            "size_bytes": 1024,
        }

        image = create_test_image(format="WEBP")
        response = client.post(
            "/api/generate/image-to-video",
            files={"image": ("test.webp", image, "image/webp")},
        )

        assert response.status_code == 202

