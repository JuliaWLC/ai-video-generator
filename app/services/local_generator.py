"""Local GPU-based video generation using HuggingFace diffusers."""

from __future__ import annotations

import os
import logging
from pathlib import Path
from typing import TYPE_CHECKING, Any, Callable

if TYPE_CHECKING:
    import torch as torch_types

logger = logging.getLogger(__name__)

# Lazy import torch to allow module to load without GPU dependencies
torch = None


def _ensure_torch():
    """Ensure torch is available."""
    global torch
    if torch is None:
        try:
            import torch as _torch
            torch = _torch
        except ImportError:
            raise ImportError(
                "PyTorch is required for local video generation. "
                "Install with: pip install torch torchvision"
            )

# Model IDs
STABLE_VIDEO_DIFFUSION_IMG2VID = "stabilityai/stable-video-diffusion-img2vid-xt"
MODELSCOPE_TEXT2VIDEO = "ali-vilab/text-to-video-ms-1.7b"
ANIMATEDIFF_MODEL = "guoyww/animatediff-motion-adapter-v1-5-2"
STABLE_DIFFUSION_BASE = "runwayml/stable-diffusion-v1-5"


class LocalVideoGenerator:
    """Local video generation using HuggingFace diffusers with GPU acceleration."""

    def __init__(
        self,
        model_cache_dir: str | None = None,
        torch_dtype: str = "float16",
        device: str | None = None,
    ):
        """Initialize the local video generator.

        Args:
            model_cache_dir: Directory to cache downloaded models
            torch_dtype: PyTorch dtype (float16 or float32)
            device: Device to use (cuda, mps, or cpu)
        """
        _ensure_torch()

        self.model_cache_dir = model_cache_dir or os.getenv(
            "LOCAL_MODEL_PATH", "./models"
        )
        self._torch_dtype_str = torch_dtype
        self.torch_dtype = (
            torch.float16 if torch_dtype == "float16" else torch.float32
        )
        self.device = device or self._get_best_device()

        # Lazy-loaded pipelines
        self._svd_pipeline = None
        self._text2video_pipeline = None
        self._animatediff_pipeline = None

        logger.info(
            f"LocalVideoGenerator initialized: device={self.device}, "
            f"dtype={self.torch_dtype}, cache_dir={self.model_cache_dir}"
        )

    def _get_best_device(self) -> str:
        """Determine the best available device."""
        if torch.cuda.is_available():
            return "cuda"
        elif hasattr(torch.backends, "mps") and torch.backends.mps.is_available():
            return "mps"
        return "cpu"

    def is_available(self) -> bool:
        """Check if local generation is available (GPU present)."""
        return self.device in ("cuda", "mps")

    def get_device_info(self) -> dict[str, Any]:
        """Get information about the available device."""
        info = {
            "device": self.device,
            "dtype": str(self.torch_dtype),
            "cache_dir": self.model_cache_dir,
        }

        if self.device == "cuda":
            info["cuda_version"] = torch.version.cuda
            info["gpu_name"] = torch.cuda.get_device_name(0)
            info["gpu_memory_total"] = f"{torch.cuda.get_device_properties(0).total_memory / 1e9:.1f} GB"
            info["gpu_memory_allocated"] = f"{torch.cuda.memory_allocated(0) / 1e9:.2f} GB"
        elif self.device == "mps":
            info["mps_available"] = True

        return info

    def get_supported_models(self) -> list[dict[str, Any]]:
        """Get list of supported local models."""
        return [
            {
                "id": "stable-video-diffusion",
                "name": "Stable Video Diffusion (SVD-XT)",
                "model_id": STABLE_VIDEO_DIFFUSION_IMG2VID,
                "supports_text_to_video": False,
                "supports_image_to_video": True,
                "min_vram_gb": 12,
                "description": "High-quality image-to-video generation",
            },
            {
                "id": "modelscope-text2video",
                "name": "ModelScope Text2Video",
                "model_id": MODELSCOPE_TEXT2VIDEO,
                "supports_text_to_video": True,
                "supports_image_to_video": False,
                "min_vram_gb": 8,
                "description": "Text-to-video generation",
            },
            {
                "id": "animatediff",
                "name": "AnimateDiff",
                "model_id": ANIMATEDIFF_MODEL,
                "supports_text_to_video": True,
                "supports_image_to_video": False,
                "min_vram_gb": 8,
                "description": "Text-to-video with motion adapter",
            },
        ]

    def _load_svd_pipeline(self):
        """Lazy-load the Stable Video Diffusion pipeline."""
        if self._svd_pipeline is None:
            try:
                from diffusers import StableVideoDiffusionPipeline

                logger.info(f"Loading SVD pipeline from {STABLE_VIDEO_DIFFUSION_IMG2VID}...")
                self._svd_pipeline = StableVideoDiffusionPipeline.from_pretrained(
                    STABLE_VIDEO_DIFFUSION_IMG2VID,
                    torch_dtype=self.torch_dtype,
                    cache_dir=self.model_cache_dir,
                )
                self._svd_pipeline.to(self.device)

                # Enable memory optimizations
                if self.device == "cuda":
                    self._svd_pipeline.enable_model_cpu_offload()
                    self._svd_pipeline.enable_vae_slicing()

                logger.info("SVD pipeline loaded successfully")
            except Exception as e:
                logger.error(f"Failed to load SVD pipeline: {e}")
                raise

        return self._svd_pipeline

    def _load_text2video_pipeline(self):
        """Lazy-load the ModelScope Text2Video pipeline."""
        if self._text2video_pipeline is None:
            try:
                from diffusers import DiffusionPipeline

                logger.info(f"Loading Text2Video pipeline from {MODELSCOPE_TEXT2VIDEO}...")
                self._text2video_pipeline = DiffusionPipeline.from_pretrained(
                    MODELSCOPE_TEXT2VIDEO,
                    torch_dtype=self.torch_dtype,
                    cache_dir=self.model_cache_dir,
                )
                self._text2video_pipeline.to(self.device)

                # Enable memory optimizations
                if self.device == "cuda":
                    self._text2video_pipeline.enable_model_cpu_offload()
                    self._text2video_pipeline.enable_vae_slicing()

                logger.info("Text2Video pipeline loaded successfully")
            except Exception as e:
                logger.error(f"Failed to load Text2Video pipeline: {e}")
                raise

        return self._text2video_pipeline

    def _load_animatediff_pipeline(self):
        """Lazy-load the AnimateDiff pipeline."""
        if self._animatediff_pipeline is None:
            try:
                from diffusers import (
                    AnimateDiffPipeline,
                    DDIMScheduler,
                    MotionAdapter,
                )

                logger.info(f"Loading AnimateDiff pipeline...")

                # Load motion adapter
                adapter = MotionAdapter.from_pretrained(
                    ANIMATEDIFF_MODEL,
                    torch_dtype=self.torch_dtype,
                    cache_dir=self.model_cache_dir,
                )

                # Load full pipeline
                self._animatediff_pipeline = AnimateDiffPipeline.from_pretrained(
                    STABLE_DIFFUSION_BASE,
                    motion_adapter=adapter,
                    torch_dtype=self.torch_dtype,
                    cache_dir=self.model_cache_dir,
                )

                # Use DDIM scheduler for better results
                self._animatediff_pipeline.scheduler = DDIMScheduler.from_config(
                    self._animatediff_pipeline.scheduler.config,
                    beta_schedule="linear",
                )

                self._animatediff_pipeline.to(self.device)

                # Enable memory optimizations
                if self.device == "cuda":
                    self._animatediff_pipeline.enable_model_cpu_offload()
                    self._animatediff_pipeline.enable_vae_slicing()

                logger.info("AnimateDiff pipeline loaded successfully")
            except Exception as e:
                logger.error(f"Failed to load AnimateDiff pipeline: {e}")
                raise

        return self._animatediff_pipeline

    def generate_text_to_video(
        self,
        prompt: str,
        negative_prompt: str | None = None,
        model: str = "modelscope-text2video",
        num_frames: int = 16,
        width: int = 256,
        height: int = 256,
        num_inference_steps: int = 25,
        guidance_scale: float = 7.5,
        seed: int | None = None,
        progress_callback: Callable[[int], None] | None = None,
    ) -> list:
        """Generate video frames from text prompt.

        Args:
            prompt: Text description of the video
            negative_prompt: What to avoid in generation
            model: Model to use (modelscope-text2video or animatediff)
            num_frames: Number of frames to generate
            width: Video width
            height: Video height
            num_inference_steps: Number of denoising steps
            guidance_scale: How closely to follow the prompt
            seed: Random seed for reproducibility
            progress_callback: Optional callback for progress updates

        Returns:
            List of PIL Image frames
        """
        if not self.is_available():
            raise RuntimeError("No GPU available for local generation")

        # Set seed for reproducibility
        generator = None
        if seed is not None:
            generator = torch.Generator(device=self.device).manual_seed(seed)

        if model == "animatediff":
            return self._generate_with_animatediff(
                prompt=prompt,
                negative_prompt=negative_prompt,
                num_frames=num_frames,
                width=width,
                height=height,
                num_inference_steps=num_inference_steps,
                guidance_scale=guidance_scale,
                generator=generator,
                progress_callback=progress_callback,
            )
        else:
            return self._generate_with_modelscope(
                prompt=prompt,
                negative_prompt=negative_prompt,
                num_frames=num_frames,
                width=width,
                height=height,
                num_inference_steps=num_inference_steps,
                guidance_scale=guidance_scale,
                generator=generator,
                progress_callback=progress_callback,
            )

    def _generate_with_modelscope(
        self,
        prompt: str,
        negative_prompt: str | None,
        num_frames: int,
        width: int,
        height: int,
        num_inference_steps: int,
        guidance_scale: float,
        generator: torch_types.Generator | None,
        progress_callback: Callable[[int], None] | None,
    ) -> list:
        """Generate video using ModelScope Text2Video."""
        pipeline = self._load_text2video_pipeline()

        logger.info(f"Generating {num_frames} frames with ModelScope: {prompt[:50]}...")

        # Callback wrapper for progress
        def callback(step, timestep, latents):
            if progress_callback:
                progress = int((step / num_inference_steps) * 100)
                progress_callback(progress)

        output = pipeline(
            prompt=prompt,
            negative_prompt=negative_prompt,
            num_frames=num_frames,
            width=width,
            height=height,
            num_inference_steps=num_inference_steps,
            guidance_scale=guidance_scale,
            generator=generator,
            callback=callback,
            callback_steps=1,
        )

        return output.frames[0]

    def _generate_with_animatediff(
        self,
        prompt: str,
        negative_prompt: str | None,
        num_frames: int,
        width: int,
        height: int,
        num_inference_steps: int,
        guidance_scale: float,
        generator: torch_types.Generator | None,
        progress_callback: Callable[[int], None] | None,
    ) -> list:
        """Generate video using AnimateDiff."""
        pipeline = self._load_animatediff_pipeline()

        logger.info(f"Generating {num_frames} frames with AnimateDiff: {prompt[:50]}...")

        # Callback wrapper for progress
        def callback(step, timestep, latents):
            if progress_callback:
                progress = int((step / num_inference_steps) * 100)
                progress_callback(progress)

        output = pipeline(
            prompt=prompt,
            negative_prompt=negative_prompt or "",
            num_frames=num_frames,
            width=width,
            height=height,
            num_inference_steps=num_inference_steps,
            guidance_scale=guidance_scale,
            generator=generator,
            callback=callback,
            callback_steps=1,
        )

        return output.frames[0]

    def generate_image_to_video(
        self,
        image_path: str,
        num_frames: int = 25,
        fps: int = 7,
        motion_bucket_id: int = 127,
        noise_aug_strength: float = 0.02,
        num_inference_steps: int = 25,
        seed: int | None = None,
        progress_callback: Callable[[int], None] | None = None,
    ) -> list:
        """Generate video frames from an input image using SVD.

        Args:
            image_path: Path to the input image
            num_frames: Number of frames to generate (14 or 25 for SVD-XT)
            fps: Frames per second (affects motion)
            motion_bucket_id: Motion intensity (1-255)
            noise_aug_strength: Noise augmentation strength
            num_inference_steps: Number of denoising steps
            seed: Random seed for reproducibility
            progress_callback: Optional callback for progress updates

        Returns:
            List of PIL Image frames
        """
        if not self.is_available():
            raise RuntimeError("No GPU available for local generation")

        from PIL import Image

        # Load and preprocess image
        image = Image.open(image_path).convert("RGB")

        # SVD expects specific dimensions
        image = image.resize((1024, 576), Image.Resampling.LANCZOS)

        pipeline = self._load_svd_pipeline()

        # Set seed for reproducibility
        generator = None
        if seed is not None:
            generator = torch.Generator(device=self.device).manual_seed(seed)

        logger.info(f"Generating {num_frames} frames with SVD from image...")

        # Callback wrapper for progress
        def callback(step, timestep, latents):
            if progress_callback:
                progress = int((step / num_inference_steps) * 100)
                progress_callback(progress)

        output = pipeline(
            image=image,
            num_frames=num_frames,
            fps=fps,
            motion_bucket_id=motion_bucket_id,
            noise_aug_strength=noise_aug_strength,
            num_inference_steps=num_inference_steps,
            generator=generator,
            callback=callback,
            callback_steps=1,
        )

        return output.frames[0]

    def frames_to_video(
        self,
        frames: list,
        output_path: str,
        fps: int = 8,
    ) -> str:
        """Convert frames to video file.

        Args:
            frames: List of PIL Image frames
            output_path: Path to save the video
            fps: Frames per second

        Returns:
            Path to the saved video
        """
        from diffusers.utils import export_to_video

        # Ensure output directory exists
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)

        export_to_video(frames, output_path, fps=fps)
        logger.info(f"Video saved to {output_path}")

        return output_path

    def download_models(self, models: list[str] | None = None) -> dict[str, bool]:
        """Pre-download models for faster inference.

        Args:
            models: List of model IDs to download, or None for all

        Returns:
            Dict of model_id: success status
        """
        from huggingface_hub import snapshot_download

        if models is None:
            models = ["stable-video-diffusion", "modelscope-text2video", "animatediff"]

        results = {}

        model_mapping = {
            "stable-video-diffusion": STABLE_VIDEO_DIFFUSION_IMG2VID,
            "modelscope-text2video": MODELSCOPE_TEXT2VIDEO,
            "animatediff": [ANIMATEDIFF_MODEL, STABLE_DIFFUSION_BASE],
        }

        for model_id in models:
            if model_id not in model_mapping:
                logger.warning(f"Unknown model: {model_id}")
                results[model_id] = False
                continue

            try:
                hf_models = model_mapping[model_id]
                if isinstance(hf_models, str):
                    hf_models = [hf_models]

                for hf_model in hf_models:
                    logger.info(f"Downloading {hf_model}...")
                    snapshot_download(
                        hf_model,
                        cache_dir=self.model_cache_dir,
                    )

                results[model_id] = True
                logger.info(f"Successfully downloaded {model_id}")
            except Exception as e:
                logger.error(f"Failed to download {model_id}: {e}")
                results[model_id] = False

        return results

    def clear_gpu_memory(self):
        """Clear GPU memory by removing loaded pipelines."""
        self._svd_pipeline = None
        self._text2video_pipeline = None
        self._animatediff_pipeline = None

        if self.device == "cuda":
            torch.cuda.empty_cache()
            logger.info("GPU memory cleared")


# Singleton instance
_generator: LocalVideoGenerator | None = None


def get_local_generator() -> LocalVideoGenerator:
    """Get local generator singleton."""
    global _generator
    if _generator is None:
        _generator = LocalVideoGenerator()
    return _generator

