"""Tests for cloud video generator service."""

from unittest.mock import MagicMock, patch

import pytest

from app.config import Settings
from app.services.cloud_generator import CloudVideoGenerator


class TestCloudGeneratorAvailability:
    """Test cloud generator availability checks."""

    def test_available_with_token(self):
        """Generator should be available when token is set."""
        with patch("app.services.cloud_generator.get_settings") as mock_settings:
            mock_settings.return_value = Settings(
                replicate_api_token="test_token",
                database_url="sqlite:///./test.db",
            )
            generator = CloudVideoGenerator()
            assert generator.is_available() is True

    def test_unavailable_without_token(self):
        """Generator should be unavailable without token."""
        with patch("app.services.cloud_generator.get_settings") as mock_settings:
            mock_settings.return_value = Settings(
                replicate_api_token="",
                database_url="sqlite:///./test.db",
            )
            generator = CloudVideoGenerator()
            assert generator.is_available() is False


class TestCloudGeneratorModels:
    """Test model configuration."""

    def test_get_model_version_svd(self):
        """Should return correct version for SVD."""
        with patch("app.services.cloud_generator.get_settings") as mock_settings:
            mock_settings.return_value = Settings(
                replicate_api_token="test",
                database_url="sqlite:///./test.db",
            )
            generator = CloudVideoGenerator()
            version = generator.get_model_version("stable-video-diffusion")
            assert "stability-ai" in version

    def test_get_model_version_modelscope(self):
        """Should return correct version for ModelScope."""
        with patch("app.services.cloud_generator.get_settings") as mock_settings:
            mock_settings.return_value = Settings(
                replicate_api_token="test",
                database_url="sqlite:///./test.db",
            )
            generator = CloudVideoGenerator()
            version = generator.get_model_version("modelscope-text2video")
            assert "text2video" in version

    def test_get_model_version_unknown_falls_back(self):
        """Unknown model should fall back to SVD."""
        with patch("app.services.cloud_generator.get_settings") as mock_settings:
            mock_settings.return_value = Settings(
                replicate_api_token="test",
                database_url="sqlite:///./test.db",
            )
            generator = CloudVideoGenerator()
            version = generator.get_model_version("unknown-model")
            assert "stability-ai" in version


class TestCloudGeneratorTextToVideo:
    """Test text-to-video generation."""

    def test_returns_error_when_unavailable(self):
        """Should return error when provider is unavailable."""
        with patch("app.services.cloud_generator.get_settings") as mock_settings:
            mock_settings.return_value = Settings(
                replicate_api_token="",
                database_url="sqlite:///./test.db",
            )
            generator = CloudVideoGenerator()
            result = generator.generate_text_to_video("Test prompt")

            assert "error" in result
            assert "not configured" in result["error"]

    @patch("app.services.cloud_generator.replicate")
    def test_successful_generation(self, mock_replicate):
        """Should return video URL on success."""
        # Mock the prediction
        mock_prediction = MagicMock()
        mock_prediction.id = "pred_123"
        mock_prediction.status = "succeeded"
        mock_prediction.output = ["https://example.com/video.mp4"]

        mock_client = MagicMock()
        mock_client.predictions.create.return_value = mock_prediction
        mock_client.predictions.get.return_value = mock_prediction

        with patch("app.services.cloud_generator.get_settings") as mock_settings:
            mock_settings.return_value = Settings(
                replicate_api_token="test_token",
                database_url="sqlite:///./test.db",
            )

            generator = CloudVideoGenerator()
            generator._client = mock_client

            result = generator.generate_text_to_video("A beautiful sunset")

            assert result["status"] == "succeeded"
            assert result["video_url"] == "https://example.com/video.mp4"
            assert result["prediction_id"] == "pred_123"

    @patch("app.services.cloud_generator.replicate")
    def test_failed_generation(self, mock_replicate):
        """Should return error on failure."""
        mock_prediction = MagicMock()
        mock_prediction.id = "pred_456"
        mock_prediction.status = "failed"
        mock_prediction.error = "Model error"

        mock_client = MagicMock()
        mock_client.predictions.create.return_value = mock_prediction
        mock_client.predictions.get.return_value = mock_prediction

        with patch("app.services.cloud_generator.get_settings") as mock_settings:
            mock_settings.return_value = Settings(
                replicate_api_token="test_token",
                database_url="sqlite:///./test.db",
            )

            generator = CloudVideoGenerator()
            generator._client = mock_client

            result = generator.generate_text_to_video("Test prompt")

            assert result["status"] == "failed"
            assert "error" in result


class TestCloudGeneratorImageToVideo:
    """Test image-to-video generation."""

    def test_returns_error_when_unavailable(self):
        """Should return error when provider is unavailable."""
        with patch("app.services.cloud_generator.get_settings") as mock_settings:
            mock_settings.return_value = Settings(
                replicate_api_token="",
                database_url="sqlite:///./test.db",
            )
            generator = CloudVideoGenerator()
            result = generator.generate_image_to_video("/path/to/image.png")

            assert "error" in result
            assert "not configured" in result["error"]

