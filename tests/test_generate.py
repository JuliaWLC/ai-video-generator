"""Tests for text-to-video generation endpoint."""

from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient


class TestTextToVideoEndpoint:
    """Test suite for POST /api/generate/text-to-video endpoint."""

    @patch("app.routers.generate.generate_text_to_video")
    def test_create_job_returns_202(self, mock_task, client: TestClient):
        """Creating a job should return 202 Accepted."""
        mock_task.delay = MagicMock()

        response = client.post(
            "/api/generate/text-to-video",
            json={"prompt": "A beautiful sunset over the ocean"},
        )

        assert response.status_code == 202

    @patch("app.routers.generate.generate_text_to_video")
    def test_create_job_returns_job_id(self, mock_task, client: TestClient):
        """Response should include a job ID."""
        mock_task.delay = MagicMock()

        response = client.post(
            "/api/generate/text-to-video",
            json={"prompt": "A cat playing piano"},
        )

        data = response.json()
        assert "job_id" in data
        assert len(data["job_id"]) == 36  # UUID length

    @patch("app.routers.generate.generate_text_to_video")
    def test_create_job_returns_status(self, mock_task, client: TestClient):
        """Response should include job status."""
        mock_task.delay = MagicMock()

        response = client.post(
            "/api/generate/text-to-video",
            json={"prompt": "A dog running in a park"},
        )

        data = response.json()
        assert data["status"] == "pending"

    @patch("app.routers.generate.generate_text_to_video")
    def test_create_job_returns_provider(self, mock_task, client: TestClient):
        """Response should include provider."""
        mock_task.delay = MagicMock()

        response = client.post(
            "/api/generate/text-to-video",
            json={"prompt": "A bird flying", "provider": "cloud"},
        )

        data = response.json()
        assert data["provider"] == "cloud"

    @patch("app.routers.generate.generate_text_to_video")
    def test_create_job_returns_model(self, mock_task, client: TestClient):
        """Response should include model name."""
        mock_task.delay = MagicMock()

        response = client.post(
            "/api/generate/text-to-video",
            json={
                "prompt": "A flower blooming",
                "model": "stable-video-diffusion",
            },
        )

        data = response.json()
        assert data["model"] == "stable-video-diffusion"

    @patch("app.routers.generate.generate_text_to_video")
    def test_create_job_returns_generation_type(self, mock_task, client: TestClient):
        """Response should include generation type."""
        mock_task.delay = MagicMock()

        response = client.post(
            "/api/generate/text-to-video",
            json={"prompt": "A waterfall"},
        )

        data = response.json()
        assert data["generation_type"] == "text-to-video"

    @patch("app.routers.generate.generate_text_to_video")
    def test_create_job_returns_created_at(self, mock_task, client: TestClient):
        """Response should include creation timestamp."""
        mock_task.delay = MagicMock()

        response = client.post(
            "/api/generate/text-to-video",
            json={"prompt": "A rainbow"},
        )

        data = response.json()
        assert "created_at" in data
        assert data["created_at"] is not None

    @patch("app.routers.generate.generate_text_to_video")
    def test_create_job_queues_task(self, mock_task, client: TestClient):
        """Job creation should queue a Celery task."""
        mock_task.delay = MagicMock()

        response = client.post(
            "/api/generate/text-to-video",
            json={"prompt": "A mountain landscape"},
        )

        assert response.status_code == 202
        mock_task.delay.assert_called_once()


class TestTextToVideoValidation:
    """Test input validation for text-to-video endpoint."""

    @patch("app.routers.generate.generate_text_to_video")
    def test_prompt_required(self, mock_task, client: TestClient):
        """Request without prompt should fail."""
        response = client.post("/api/generate/text-to-video", json={})

        assert response.status_code == 422

    @patch("app.routers.generate.generate_text_to_video")
    def test_prompt_min_length(self, mock_task, client: TestClient):
        """Prompt must have minimum length."""
        response = client.post(
            "/api/generate/text-to-video",
            json={"prompt": ""},
        )

        assert response.status_code == 422

    @patch("app.routers.generate.generate_text_to_video")
    def test_duration_bounds(self, mock_task, client: TestClient):
        """Duration must be within bounds."""
        mock_task.delay = MagicMock()

        # Too high
        response = client.post(
            "/api/generate/text-to-video",
            json={"prompt": "Test", "duration": 100},
        )
        assert response.status_code == 422

        # Too low
        response = client.post(
            "/api/generate/text-to-video",
            json={"prompt": "Test", "duration": 0},
        )
        assert response.status_code == 422

    @patch("app.routers.generate.generate_text_to_video")
    def test_valid_provider(self, mock_task, client: TestClient):
        """Provider must be 'cloud' or 'local'."""
        response = client.post(
            "/api/generate/text-to-video",
            json={"prompt": "Test", "provider": "invalid"},
        )

        assert response.status_code == 422

    @patch("app.routers.generate.generate_text_to_video")
    def test_invalid_model_for_cloud(self, mock_task, client: TestClient):
        """Invalid model for cloud provider should fail."""
        mock_task.delay = MagicMock()

        response = client.post(
            "/api/generate/text-to-video",
            json={
                "prompt": "Test",
                "provider": "cloud",
                "model": "invalid-model",
            },
        )

        assert response.status_code == 400

    @patch("app.routers.generate.generate_text_to_video")
    def test_fps_bounds(self, mock_task, client: TestClient):
        """FPS must be within bounds."""
        # Too high
        response = client.post(
            "/api/generate/text-to-video",
            json={"prompt": "Test", "fps": 100},
        )
        assert response.status_code == 422


class TestTextToVideoProviderAvailability:
    """Test provider availability checks."""

    def test_cloud_unavailable_returns_503(self, client_no_cloud: TestClient):
        """Request to cloud when unavailable should return 503."""
        response = client_no_cloud.post(
            "/api/generate/text-to-video",
            json={"prompt": "Test prompt", "provider": "cloud"},
        )

        assert response.status_code == 503

    @patch("app.routers.generate.generate_text_to_video_local")
    def test_local_provider_accepted(self, mock_task, client: TestClient):
        """Local provider requests should be accepted."""
        mock_task.delay = MagicMock()

        response = client.post(
            "/api/generate/text-to-video",
            json={
                "prompt": "Test",
                "provider": "local",
                "model": "stable-video-diffusion-local",
            },
        )

        # Should be accepted and queued for local GPU processing
        assert response.status_code == 202
        data = response.json()
        assert data["message"] == "Job queued for local GPU processing"
        mock_task.delay.assert_called_once()


class TestJobSettings:
    """Test that job settings are properly stored."""

    @patch("app.routers.generate.generate_text_to_video")
    def test_settings_stored_in_job(self, mock_task, client: TestClient):
        """Job should store all generation settings."""
        mock_task.delay = MagicMock()

        response = client.post(
            "/api/generate/text-to-video",
            json={
                "prompt": "Test prompt",
                "negative_prompt": "blurry",
                "duration": 5,
                "width": 512,
                "height": 512,
                "fps": 12,
                "num_frames": 30,
                "num_inference_steps": 30,
                "guidance_scale": 8.0,
                "seed": 42,
            },
        )

        assert response.status_code == 202

    @patch("app.routers.generate.generate_text_to_video")
    def test_default_settings_used(self, mock_task, client: TestClient):
        """Default settings should be used when not specified."""
        mock_task.delay = MagicMock()

        response = client.post(
            "/api/generate/text-to-video",
            json={"prompt": "Simple test"},
        )

        assert response.status_code == 202
        data = response.json()
        assert data["model"] == "stable-video-diffusion"
        assert data["provider"] == "cloud"

