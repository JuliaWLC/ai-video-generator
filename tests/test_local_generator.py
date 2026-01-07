"""Tests for local video generator service."""

from unittest.mock import MagicMock, patch

import pytest

# Skip all tests if torch is not available
try:
    import torch
    HAS_TORCH = True
except ImportError:
    HAS_TORCH = False

pytestmark = pytest.mark.skipif(not HAS_TORCH, reason="PyTorch not installed")


class TestLocalGeneratorInit:
    """Tests for LocalVideoGenerator initialization."""

    def test_init_defaults(self):
        """Test initialization with default values."""
        with patch("torch.cuda.is_available", return_value=False):
            with patch.object(torch.backends, "mps", create=True) as mock_mps:
                mock_mps.is_available.return_value = False

                from app.services.local_generator import LocalVideoGenerator

                generator = LocalVideoGenerator()

                assert generator.model_cache_dir is not None
                assert generator.device == "cpu"

    def test_init_with_cuda(self):
        """Test initialization when CUDA is available."""
        with patch("torch.cuda.is_available", return_value=True):
            from app.services.local_generator import LocalVideoGenerator

            generator = LocalVideoGenerator()
            assert generator.device == "cuda"

    def test_init_custom_cache_dir(self):
        """Test initialization with custom cache directory."""
        with patch("torch.cuda.is_available", return_value=False):
            with patch.object(torch.backends, "mps", create=True) as mock_mps:
                mock_mps.is_available.return_value = False

                from app.services.local_generator import LocalVideoGenerator

                generator = LocalVideoGenerator(model_cache_dir="/custom/path")
                assert generator.model_cache_dir == "/custom/path"

    def test_init_float32_dtype(self):
        """Test initialization with float32 dtype."""
        with patch("torch.cuda.is_available", return_value=False):
            with patch.object(torch.backends, "mps", create=True) as mock_mps:
                mock_mps.is_available.return_value = False

                from app.services.local_generator import LocalVideoGenerator

                generator = LocalVideoGenerator(torch_dtype="float32")
                assert generator.torch_dtype == torch.float32


class TestLocalGeneratorAvailability:
    """Tests for availability checks."""

    def test_is_available_with_cuda(self):
        """Test availability with CUDA."""
        with patch("torch.cuda.is_available", return_value=True):
            from app.services.local_generator import LocalVideoGenerator

            generator = LocalVideoGenerator()
            assert generator.is_available() is True

    def test_is_available_without_gpu(self):
        """Test availability without GPU."""
        with patch("torch.cuda.is_available", return_value=False):
            with patch.object(torch.backends, "mps", create=True) as mock_mps:
                mock_mps.is_available.return_value = False

                from app.services.local_generator import LocalVideoGenerator

                generator = LocalVideoGenerator()
                assert generator.is_available() is False


class TestGetSupportedModels:
    """Tests for getting supported models."""

    def test_get_supported_models(self):
        """Test getting list of supported models."""
        with patch("torch.cuda.is_available", return_value=False):
            with patch.object(torch.backends, "mps", create=True) as mock_mps:
                mock_mps.is_available.return_value = False

                from app.services.local_generator import LocalVideoGenerator

                generator = LocalVideoGenerator()
                models = generator.get_supported_models()

                assert isinstance(models, list)
                assert len(models) >= 3

                for model in models:
                    assert "id" in model
                    assert "name" in model
                    assert "model_id" in model
                    assert "supports_text_to_video" in model
                    assert "supports_image_to_video" in model
                    assert "min_vram_gb" in model

    def test_svd_model_info(self):
        """Test SVD model information."""
        with patch("torch.cuda.is_available", return_value=False):
            with patch.object(torch.backends, "mps", create=True) as mock_mps:
                mock_mps.is_available.return_value = False

                from app.services.local_generator import LocalVideoGenerator

                generator = LocalVideoGenerator()
                models = generator.get_supported_models()

                svd = next(m for m in models if m["id"] == "stable-video-diffusion")
                assert svd["supports_image_to_video"] is True
                assert svd["supports_text_to_video"] is False


class TestDeviceInfo:
    """Tests for device information."""

    def test_get_device_info_cpu(self):
        """Test device info on CPU."""
        with patch("torch.cuda.is_available", return_value=False):
            with patch.object(torch.backends, "mps", create=True) as mock_mps:
                mock_mps.is_available.return_value = False

                from app.services.local_generator import LocalVideoGenerator

                generator = LocalVideoGenerator()
                info = generator.get_device_info()

                assert info["device"] == "cpu"
                assert "dtype" in info
                assert "cache_dir" in info

    def test_get_device_info_cuda(self):
        """Test device info with CUDA (mocked)."""
        mock_props = MagicMock()
        mock_props.total_memory = 16 * 1e9

        with patch("torch.cuda.is_available", return_value=True):
            with patch("torch.cuda.get_device_name", return_value="NVIDIA RTX 4090"):
                with patch("torch.cuda.get_device_properties", return_value=mock_props):
                    with patch("torch.cuda.memory_allocated", return_value=0):
                        with patch("torch.version.cuda", "12.1"):
                            from app.services.local_generator import LocalVideoGenerator

                            generator = LocalVideoGenerator()
                            info = generator.get_device_info()

                            assert info["device"] == "cuda"
                            assert "cuda_version" in info
                            assert "gpu_name" in info


class TestClearGpuMemory:
    """Tests for GPU memory clearing."""

    def test_clear_gpu_memory_cpu(self):
        """Test clearing GPU memory on CPU (no-op)."""
        with patch("torch.cuda.is_available", return_value=False):
            with patch.object(torch.backends, "mps", create=True) as mock_mps:
                mock_mps.is_available.return_value = False

                from app.services.local_generator import LocalVideoGenerator

                generator = LocalVideoGenerator()
                generator.clear_gpu_memory()

                assert generator._svd_pipeline is None
                assert generator._text2video_pipeline is None
                assert generator._animatediff_pipeline is None

    def test_clear_gpu_memory_cuda(self):
        """Test clearing GPU memory with CUDA."""
        with patch("torch.cuda.is_available", return_value=True):
            with patch("torch.cuda.empty_cache") as mock_empty:
                from app.services.local_generator import LocalVideoGenerator

                generator = LocalVideoGenerator()
                generator.clear_gpu_memory()

                mock_empty.assert_called_once()


class TestTextToVideoErrors:
    """Tests for text-to-video error handling."""

    def test_generate_without_gpu(self):
        """Test generation fails without GPU."""
        with patch("torch.cuda.is_available", return_value=False):
            with patch.object(torch.backends, "mps", create=True) as mock_mps:
                mock_mps.is_available.return_value = False

                from app.services.local_generator import LocalVideoGenerator

                generator = LocalVideoGenerator()

                with pytest.raises(RuntimeError, match="No GPU available"):
                    generator.generate_text_to_video(
                        prompt="test prompt",
                    )


class TestImageToVideoErrors:
    """Tests for image-to-video error handling."""

    def test_generate_without_gpu(self):
        """Test generation fails without GPU."""
        with patch("torch.cuda.is_available", return_value=False):
            with patch.object(torch.backends, "mps", create=True) as mock_mps:
                mock_mps.is_available.return_value = False

                from app.services.local_generator import LocalVideoGenerator

                generator = LocalVideoGenerator()

                with pytest.raises(RuntimeError, match="No GPU available"):
                    generator.generate_image_to_video(
                        image_path="/path/to/image.png",
                    )


class TestSingleton:
    """Tests for singleton instance."""

    def test_get_local_generator_singleton(self):
        """Test that get_local_generator returns singleton."""
        with patch("torch.cuda.is_available", return_value=False):
            with patch.object(torch.backends, "mps", create=True) as mock_mps:
                mock_mps.is_available.return_value = False

                from app.services.local_generator import get_local_generator
                import app.services.local_generator as module

                module._generator = None

                gen1 = get_local_generator()
                gen2 = get_local_generator()

                assert gen1 is gen2
