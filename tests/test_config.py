"""Tests for configuration endpoint."""

import pytest
from fastapi.testclient import TestClient


class TestConfigEndpoint:
    """Test suite for GET /api/config endpoint."""

    def test_config_returns_200(self, client: TestClient):
        """Config endpoint should return 200 OK."""
        response = client.get("/api/config")
        assert response.status_code == 200

    def test_config_includes_providers(self, client: TestClient):
        """Config endpoint should include provider list."""
        response = client.get("/api/config")
        data = response.json()

        assert "providers" in data
        assert isinstance(data["providers"], list)
        assert len(data["providers"]) >= 2  # cloud and local

    def test_config_provider_structure(self, client: TestClient):
        """Each provider should have required fields."""
        response = client.get("/api/config")
        data = response.json()

        for provider in data["providers"]:
            assert "id" in provider
            assert "name" in provider
            assert "available" in provider
            assert provider["id"] in ["cloud", "local"]

    def test_config_cloud_available_with_token(self, client: TestClient):
        """Cloud provider should be available when token is set."""
        response = client.get("/api/config")
        data = response.json()

        cloud_provider = next(p for p in data["providers"] if p["id"] == "cloud")
        assert cloud_provider["available"] is True

    def test_config_cloud_unavailable_without_token(self, client_no_cloud: TestClient):
        """Cloud provider should be unavailable without token."""
        response = client_no_cloud.get("/api/config")
        data = response.json()

        cloud_provider = next(p for p in data["providers"] if p["id"] == "cloud")
        assert cloud_provider["available"] is False

    def test_config_includes_models(self, client: TestClient):
        """Config endpoint should include model list."""
        response = client.get("/api/config")
        data = response.json()

        assert "models" in data
        assert isinstance(data["models"], list)
        assert len(data["models"]) >= 1

    def test_config_model_structure(self, client: TestClient):
        """Each model should have required fields."""
        response = client.get("/api/config")
        data = response.json()

        for model in data["models"]:
            assert "id" in model
            assert "name" in model
            assert "provider" in model
            assert "type" in model
            assert "description" in model
            assert "gpu_required" in model
            assert "default_settings" in model

    def test_config_model_types(self, client: TestClient):
        """Model types should be valid."""
        response = client.get("/api/config")
        data = response.json()

        valid_types = ["text-to-video", "image-to-video"]
        for model in data["models"]:
            for model_type in model["type"]:
                assert model_type in valid_types

    def test_config_includes_defaults(self, client: TestClient):
        """Config endpoint should include default settings."""
        response = client.get("/api/config")
        data = response.json()

        assert "defaults" in data
        defaults = data["defaults"]

        assert "duration" in defaults
        assert "width" in defaults
        assert "height" in defaults
        assert "fps" in defaults
        assert "num_frames" in defaults

    def test_config_default_values(self, client: TestClient):
        """Default values should be reasonable."""
        response = client.get("/api/config")
        data = response.json()

        defaults = data["defaults"]
        assert defaults["duration"] > 0
        assert defaults["width"] > 0
        assert defaults["height"] > 0
        assert defaults["fps"] > 0
        assert defaults["num_frames"] > 0

    def test_config_includes_image_formats(self, client: TestClient):
        """Config endpoint should include supported image formats."""
        response = client.get("/api/config")
        data = response.json()

        assert "supported_image_formats" in data
        formats = data["supported_image_formats"]

        assert "png" in formats
        assert "jpg" in formats

    def test_config_includes_max_video_size(self, client: TestClient):
        """Config endpoint should include max video size."""
        response = client.get("/api/config")
        data = response.json()

        assert "max_video_size_mb" in data
        assert data["max_video_size_mb"] > 0


class TestModelAvailability:
    """Test model availability based on provider configuration."""

    def test_cloud_models_listed(self, client: TestClient):
        """Cloud models should be listed when cloud is available."""
        response = client.get("/api/config")
        data = response.json()

        cloud_models = [m for m in data["models"] if m["provider"] == "cloud"]
        assert len(cloud_models) >= 1

    def test_local_models_listed(self, client: TestClient):
        """Local models should be listed."""
        response = client.get("/api/config")
        data = response.json()

        local_models = [m for m in data["models"] if m["provider"] == "local"]
        assert len(local_models) >= 1

    def test_svd_model_supports_both_types(self, client: TestClient):
        """SVD model should support both text-to-video and image-to-video."""
        response = client.get("/api/config")
        data = response.json()

        svd_model = next(
            (m for m in data["models"] if m["id"] == "stable-video-diffusion"),
            None,
        )

        if svd_model:
            assert "text-to-video" in svd_model["type"]
            assert "image-to-video" in svd_model["type"]

