"""API client for communicating with the FastAPI backend."""

import os
from typing import Any, BinaryIO

import httpx

# API base URL - configurable via environment
API_URL = os.getenv("API_URL", "http://localhost:8080")


class APIClient:
    """Client for the AI Video Generator API."""

    def __init__(self, base_url: str | None = None):
        """Initialize the API client."""
        self.base_url = base_url or API_URL
        self.timeout = httpx.Timeout(30.0, read=120.0)

    def _get(self, endpoint: str, params: dict | None = None) -> dict:
        """Make a GET request."""
        with httpx.Client(timeout=self.timeout) as client:
            response = client.get(f"{self.base_url}{endpoint}", params=params)
            response.raise_for_status()
            return response.json()

    def _post(self, endpoint: str, json: dict | None = None) -> dict:
        """Make a POST request with JSON body."""
        with httpx.Client(timeout=self.timeout) as client:
            response = client.post(f"{self.base_url}{endpoint}", json=json)
            response.raise_for_status()
            return response.json()

    def _post_form(
        self,
        endpoint: str,
        data: dict | None = None,
        files: dict | None = None,
    ) -> dict:
        """Make a POST request with form data and files."""
        with httpx.Client(timeout=self.timeout) as client:
            response = client.post(
                f"{self.base_url}{endpoint}",
                data=data,
                files=files,
            )
            response.raise_for_status()
            return response.json()

    def _delete(self, endpoint: str) -> dict:
        """Make a DELETE request."""
        with httpx.Client(timeout=self.timeout) as client:
            response = client.delete(f"{self.base_url}{endpoint}")
            response.raise_for_status()
            return response.json()

    # Health & Config
    def health(self) -> dict:
        """Get API health status."""
        return self._get("/health")

    def config(self) -> dict:
        """Get API configuration."""
        return self._get("/api/config")

    # Generation
    def generate_text_to_video(
        self,
        prompt: str,
        negative_prompt: str | None = None,
        provider: str = "cloud",
        model: str = "stable-video-diffusion",
        duration: int = 4,
        width: int = 1024,
        height: int = 576,
        fps: int = 8,
        num_frames: int = 25,
        num_inference_steps: int = 25,
        guidance_scale: float = 7.5,
        seed: int | None = None,
    ) -> dict:
        """Submit a text-to-video generation job."""
        payload = {
            "prompt": prompt,
            "negative_prompt": negative_prompt,
            "provider": provider,
            "model": model,
            "duration": duration,
            "width": width,
            "height": height,
            "fps": fps,
            "num_frames": num_frames,
            "num_inference_steps": num_inference_steps,
            "guidance_scale": guidance_scale,
            "seed": seed,
        }
        return self._post("/api/generate/text-to-video", json=payload)

    def generate_image_to_video(
        self,
        image: BinaryIO,
        filename: str,
        prompt: str | None = None,
        negative_prompt: str | None = None,
        provider: str = "cloud",
        model: str = "stable-video-diffusion",
        fps: int = 8,
        num_frames: int = 25,
        motion_bucket_id: int = 127,
        noise_aug_strength: float = 0.02,
        num_inference_steps: int = 25,
        seed: int | None = None,
    ) -> dict:
        """Submit an image-to-video generation job."""
        data = {
            "prompt": prompt or "",
            "negative_prompt": negative_prompt or "",
            "provider": provider,
            "model": model,
            "fps": str(fps),
            "num_frames": str(num_frames),
            "motion_bucket_id": str(motion_bucket_id),
            "noise_aug_strength": str(noise_aug_strength),
            "num_inference_steps": str(num_inference_steps),
        }
        if seed is not None:
            data["seed"] = str(seed)

        files = {"image": (filename, image, "image/png")}
        return self._post_form("/api/generate/image-to-video", data=data, files=files)

    # Jobs
    def list_jobs(
        self,
        page: int = 1,
        limit: int = 20,
        status: str | None = None,
        provider: str | None = None,
        generation_type: str | None = None,
    ) -> dict:
        """List jobs with optional filters."""
        params = {"page": page, "limit": limit}
        if status:
            params["status"] = status
        if provider:
            params["provider"] = provider
        if generation_type:
            params["generation_type"] = generation_type
        return self._get("/api/jobs", params=params)

    def get_job(self, job_id: str) -> dict:
        """Get job details."""
        return self._get(f"/api/jobs/{job_id}")

    def get_job_status(self, job_id: str) -> dict:
        """Get quick job status."""
        return self._get(f"/api/jobs/{job_id}/status")

    def delete_job(self, job_id: str) -> dict:
        """Delete or cancel a job."""
        return self._delete(f"/api/jobs/{job_id}")

    # Videos
    def list_videos(
        self,
        page: int = 1,
        limit: int = 20,
        model: str | None = None,
        provider: str | None = None,
    ) -> dict:
        """List videos with optional filters."""
        params = {"page": page, "limit": limit}
        if model:
            params["model"] = model
        if provider:
            params["provider"] = provider
        return self._get("/api/videos", params=params)

    def get_video_info(self, video_id: str) -> dict:
        """Get video metadata."""
        return self._get(f"/api/videos/{video_id}/info")

    def get_video_url(self, video_id: str, stream: bool = False) -> str:
        """Get URL for video download/stream."""
        url = f"{self.base_url}/api/videos/{video_id}"
        if stream:
            url += "?stream=true"
        return url

    def get_thumbnail_url(self, video_id: str) -> str:
        """Get URL for video thumbnail."""
        return f"{self.base_url}/api/videos/{video_id}/thumbnail"

    def delete_video(self, video_id: str) -> dict:
        """Delete a video."""
        return self._delete(f"/api/videos/{video_id}")


# Singleton instance
_client: APIClient | None = None


def get_client() -> APIClient:
    """Get API client singleton."""
    global _client
    if _client is None:
        _client = APIClient()
    return _client

