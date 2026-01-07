"""Video generator factory and interface."""

from typing import Any, Protocol

from app.config import get_settings
from app.services.cloud_generator import CloudVideoGenerator


class VideoGenerator(Protocol):
    """Protocol for video generators."""

    def is_available(self) -> bool:
        """Check if generator is available."""
        ...

    def generate_text_to_video(
        self,
        prompt: str,
        negative_prompt: str | None = None,
        model: str = "stable-video-diffusion",
        settings: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Generate video from text prompt."""
        ...

    def generate_image_to_video(
        self,
        image_path: str,
        prompt: str | None = None,
        model: str = "stable-video-diffusion",
        settings: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Generate video from image."""
        ...


def get_generator(provider: str = "cloud") -> VideoGenerator:
    """
    Factory function to get the appropriate video generator.

    Args:
        provider: "cloud" or "local"

    Returns:
        VideoGenerator instance
    """
    settings = get_settings()

    if provider == "cloud":
        return CloudVideoGenerator()
    elif provider == "local":
        # Local generator will be implemented in Phase 7
        # For now, return cloud as fallback
        raise NotImplementedError("Local generator not yet implemented (Phase 7)")
    else:
        raise ValueError(f"Unknown provider: {provider}")

