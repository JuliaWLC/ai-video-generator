"""Cloud video generator using Replicate API."""

import time
from typing import Any

import replicate

from app.config import get_settings


class CloudVideoGenerator:
    """Video generator using Replicate cloud API."""

    # Model mappings for Replicate
    MODELS = {
        "stable-video-diffusion": "stability-ai/stable-video-diffusion:3f0457e4619daac51203dedb472816fd4af51f3149fa7a9e0b5ffcf1b8172438",
        "modelscope-text2video": "cjwbw/text2video-zero:3f266db2f6caba25deddc7f61f97847ed61de9eb5bb35a0e8c0c0b5afcb8c40b",
    }

    def __init__(self):
        """Initialize the cloud generator."""
        self.settings = get_settings()
        self._client = None

    @property
    def client(self):
        """Get or create Replicate client."""
        if self._client is None:
            if not self.settings.replicate_api_token:
                raise ValueError("REPLICATE_API_TOKEN not configured")
            self._client = replicate.Client(api_token=self.settings.replicate_api_token)
        return self._client

    def is_available(self) -> bool:
        """Check if cloud provider is available."""
        return bool(self.settings.replicate_api_token)

    def get_model_version(self, model: str) -> str:
        """Get Replicate model version string."""
        return self.MODELS.get(model, self.MODELS["stable-video-diffusion"])

    def generate_text_to_video(
        self,
        prompt: str,
        negative_prompt: str | None = None,
        model: str = "stable-video-diffusion",
        settings: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """
        Generate video from text prompt.

        Args:
            prompt: Text description of the video
            negative_prompt: Things to avoid in the video
            model: Model identifier
            settings: Generation settings (fps, duration, etc.)

        Returns:
            dict with video_url, prediction_id, or error
        """
        if not self.is_available():
            return {"error": "Cloud provider not configured"}

        settings = settings or {}

        try:
            model_version = self.get_model_version(model)

            # Build input parameters based on model
            if "stable-video-diffusion" in model_version:
                # SVD needs an image input for img2vid, but for text2vid
                # we'll use a different approach or model
                input_params = {
                    "prompt": prompt,
                    "video_length": settings.get("num_frames", 25),
                    "sizing_strategy": "maintain_aspect_ratio",
                    "frames_per_second": settings.get("fps", 8),
                    "motion_bucket_id": settings.get("motion_bucket_id", 127),
                    "cond_aug": settings.get("cond_aug", 0.02),
                    "decoding_t": settings.get("decoding_t", 7),
                    "seed": settings.get("seed"),
                }
            else:
                # ModelScope or other text2video models
                input_params = {
                    "prompt": prompt,
                    "num_frames": settings.get("num_frames", 25),
                    "num_inference_steps": settings.get("num_inference_steps", 50),
                    "fps": settings.get("fps", 8),
                    "guidance_scale": settings.get("guidance_scale", 7.5),
                }

            if negative_prompt:
                input_params["negative_prompt"] = negative_prompt

            # Remove None values
            input_params = {k: v for k, v in input_params.items() if v is not None}

            # Run prediction
            prediction = self.client.predictions.create(
                version=model_version,
                input=input_params,
            )

            # Wait for completion (with polling)
            prediction_id = prediction.id
            max_wait = 600  # 10 minutes timeout
            poll_interval = 5
            elapsed = 0

            while elapsed < max_wait:
                prediction = self.client.predictions.get(prediction_id)

                if prediction.status == "succeeded":
                    output = prediction.output
                    # Output can be a URL string or a list
                    if isinstance(output, list) and len(output) > 0:
                        video_url = output[0]
                    elif isinstance(output, str):
                        video_url = output
                    else:
                        video_url = str(output)

                    return {
                        "video_url": video_url,
                        "prediction_id": prediction_id,
                        "status": "succeeded",
                    }

                elif prediction.status == "failed":
                    return {
                        "error": prediction.error or "Generation failed",
                        "prediction_id": prediction_id,
                        "status": "failed",
                    }

                elif prediction.status == "canceled":
                    return {
                        "error": "Generation was canceled",
                        "prediction_id": prediction_id,
                        "status": "canceled",
                    }

                time.sleep(poll_interval)
                elapsed += poll_interval

            return {
                "error": "Generation timed out",
                "prediction_id": prediction_id,
                "status": "timeout",
            }

        except replicate.exceptions.ReplicateError as e:
            return {"error": f"Replicate API error: {str(e)}"}
        except Exception as e:
            return {"error": f"Generation failed: {str(e)}"}

    def generate_image_to_video(
        self,
        image_path: str,
        prompt: str | None = None,
        model: str = "stable-video-diffusion",
        settings: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """
        Generate video from image.

        Args:
            image_path: Path to input image
            prompt: Optional text prompt
            model: Model identifier
            settings: Generation settings

        Returns:
            dict with video_url, prediction_id, or error
        """
        if not self.is_available():
            return {"error": "Cloud provider not configured"}

        settings = settings or {}

        try:
            model_version = self.get_model_version(model)

            # Read image file
            with open(image_path, "rb") as f:
                image_data = f.read()

            input_params = {
                "input_image": image_data,
                "video_length": settings.get("num_frames", 25),
                "sizing_strategy": "maintain_aspect_ratio",
                "frames_per_second": settings.get("fps", 8),
                "motion_bucket_id": settings.get("motion_bucket_id", 127),
                "cond_aug": settings.get("cond_aug", 0.02),
                "decoding_t": settings.get("decoding_t", 7),
                "seed": settings.get("seed"),
            }

            if prompt:
                input_params["prompt"] = prompt

            # Remove None values
            input_params = {k: v for k, v in input_params.items() if v is not None}

            # Run prediction
            prediction = self.client.predictions.create(
                version=model_version,
                input=input_params,
            )

            # Wait for completion
            prediction_id = prediction.id
            max_wait = 600
            poll_interval = 5
            elapsed = 0

            while elapsed < max_wait:
                prediction = self.client.predictions.get(prediction_id)

                if prediction.status == "succeeded":
                    output = prediction.output
                    if isinstance(output, list) and len(output) > 0:
                        video_url = output[0]
                    elif isinstance(output, str):
                        video_url = output
                    else:
                        video_url = str(output)

                    return {
                        "video_url": video_url,
                        "prediction_id": prediction_id,
                        "status": "succeeded",
                    }

                elif prediction.status == "failed":
                    return {
                        "error": prediction.error or "Generation failed",
                        "prediction_id": prediction_id,
                        "status": "failed",
                    }

                elif prediction.status == "canceled":
                    return {
                        "error": "Generation was canceled",
                        "prediction_id": prediction_id,
                        "status": "canceled",
                    }

                time.sleep(poll_interval)
                elapsed += poll_interval

            return {
                "error": "Generation timed out",
                "prediction_id": prediction_id,
                "status": "timeout",
            }

        except Exception as e:
            return {"error": f"Generation failed: {str(e)}"}

