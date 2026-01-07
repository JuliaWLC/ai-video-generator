"""Tests for models router."""

from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient

# Skip all tests if torch is not available
try:
    import torch
    HAS_TORCH = True
except ImportError:
    HAS_TORCH = False

pytestmark = pytest.mark.skipif(not HAS_TORCH, reason="PyTorch not installed")


@pytest.fixture
def client():
    """Create test client."""
    from app.main import app
    return TestClient(app)


class TestListLocalModels:
    """Tests for GET /api/models/local endpoint."""

    def test_list_models_returns_200(self, client):
        """Test endpoint returns 200."""
        with patch("torch.cuda.is_available", return_value=False):
            with patch.object(torch.backends, "mps", create=True) as mock_mps:
                mock_mps.is_available.return_value = False
                response = client.get("/api/models/local")
                assert response.status_code == 200

    def test_list_models_response_structure(self, client):
        """Test response has correct structure."""
        with patch("torch.cuda.is_available", return_value=False):
            with patch.object(torch.backends, "mps", create=True) as mock_mps:
                mock_mps.is_available.return_value = False
                response = client.get("/api/models/local")
                data = response.json()

                assert "models" in data
                assert "device" in data
                assert "device_available" in data
                assert isinstance(data["models"], list)

    def test_list_models_contains_svd(self, client):
        """Test response contains SVD model."""
        with patch("torch.cuda.is_available", return_value=False):
            with patch.object(torch.backends, "mps", create=True) as mock_mps:
                mock_mps.is_available.return_value = False
                response = client.get("/api/models/local")
                data = response.json()

                model_ids = [m["id"] for m in data["models"]]
                assert "stable-video-diffusion" in model_ids

    def test_list_models_model_fields(self, client):
        """Test model entries have required fields."""
        with patch("torch.cuda.is_available", return_value=False):
            with patch.object(torch.backends, "mps", create=True) as mock_mps:
                mock_mps.is_available.return_value = False
                response = client.get("/api/models/local")
                data = response.json()

                for model in data["models"]:
                    assert "id" in model
                    assert "name" in model
                    assert "model_id" in model
                    assert "supports_text_to_video" in model
                    assert "supports_image_to_video" in model
                    assert "min_vram_gb" in model
                    assert "description" in model


class TestGetDeviceInfo:
    """Tests for GET /api/models/local/device endpoint."""

    def test_device_info_returns_200(self, client):
        """Test endpoint returns 200."""
        with patch("torch.cuda.is_available", return_value=False):
            with patch.object(torch.backends, "mps", create=True) as mock_mps:
                mock_mps.is_available.return_value = False
                response = client.get("/api/models/local/device")
                assert response.status_code == 200

    def test_device_info_cpu(self, client):
        """Test device info on CPU."""
        with patch("torch.cuda.is_available", return_value=False):
            with patch.object(torch.backends, "mps", create=True) as mock_mps:
                mock_mps.is_available.return_value = False
                response = client.get("/api/models/local/device")
                data = response.json()

                assert data["device"] == "cpu"
                assert "dtype" in data
                assert "cache_dir" in data


class TestDownloadModels:
    """Tests for POST /api/models/local/download endpoint."""

    def test_download_all_models(self, client):
        """Test downloading all models."""
        with patch("torch.cuda.is_available", return_value=False):
            with patch.object(torch.backends, "mps", create=True) as mock_mps:
                mock_mps.is_available.return_value = False
                response = client.post(
                    "/api/models/local/download",
                    json={},
                )
                assert response.status_code == 200

                data = response.json()
                assert data["status"] == "started"
                assert "models" in data

    def test_download_specific_models(self, client):
        """Test downloading specific models."""
        with patch("torch.cuda.is_available", return_value=False):
            with patch.object(torch.backends, "mps", create=True) as mock_mps:
                mock_mps.is_available.return_value = False
                response = client.post(
                    "/api/models/local/download",
                    json={"models": ["stable-video-diffusion"]},
                )
                assert response.status_code == 200

                data = response.json()
                assert data["status"] == "started"
                assert "stable-video-diffusion" in data["models"]

    def test_download_invalid_model(self, client):
        """Test downloading invalid model returns 400."""
        with patch("torch.cuda.is_available", return_value=False):
            with patch.object(torch.backends, "mps", create=True) as mock_mps:
                mock_mps.is_available.return_value = False
                response = client.post(
                    "/api/models/local/download",
                    json={"models": ["invalid-model"]},
                )
                assert response.status_code == 400


class TestClearCache:
    """Tests for POST /api/models/local/clear-cache endpoint."""

    def test_clear_cache_returns_200(self, client):
        """Test endpoint returns 200."""
        with patch("torch.cuda.is_available", return_value=False):
            with patch.object(torch.backends, "mps", create=True) as mock_mps:
                mock_mps.is_available.return_value = False
                response = client.post("/api/models/local/clear-cache")
                assert response.status_code == 200

    def test_clear_cache_response(self, client):
        """Test clear cache response."""
        with patch("torch.cuda.is_available", return_value=False):
            with patch.object(torch.backends, "mps", create=True) as mock_mps:
                mock_mps.is_available.return_value = False
                response = client.post("/api/models/local/clear-cache")
                data = response.json()

                assert data["status"] == "success"
                assert "message" in data


class TestLocalGenerationEndpoint:
    """Tests for local generation through the generate endpoint."""

    def test_text_to_video_local_queued(self, client):
        """Test local text-to-video job is queued."""
        with patch(
            "app.tasks.video_tasks.generate_text_to_video_local.delay"
        ) as mock_delay:
            response = client.post(
                "/api/generate/text-to-video",
                json={
                    "prompt": "A sunset over the ocean",
                    "provider": "local",
                    "model": "animatediff-local",
                },
            )

            assert response.status_code == 202
            data = response.json()

            assert data["provider"] == "local"
            assert data["model"] == "animatediff-local"
            assert "job_id" in data
            assert data["message"] == "Job queued for local GPU processing"

            mock_delay.assert_called_once()
