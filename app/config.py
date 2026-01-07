"""Application configuration using pydantic-settings."""

from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # API Configuration
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    debug: bool = False

    # Database
    database_url: str = "sqlite:///./data/ai_video.db"

    # Redis
    redis_url: str = "redis://localhost:6379/0"

    # Provider Settings
    default_provider: Literal["cloud", "local"] = "cloud"

    # Replicate API (Cloud)
    replicate_api_token: str = ""

    # HuggingFace (Local)
    huggingface_token: str = ""
    local_model_path: str = "./models"

    # Storage
    storage_path: str = "./storage/videos"
    max_video_size_mb: int = 500

    # Video Generation Defaults
    default_video_duration: int = 4
    default_video_width: int = 1024
    default_video_height: int = 576
    default_video_fps: int = 8
    default_num_frames: int = 25

    # Local GPU Settings
    cuda_visible_devices: str = "0"
    torch_dtype: str = "float16"

    @property
    def is_cloud_available(self) -> bool:
        """Check if cloud provider is configured."""
        return bool(self.replicate_api_token)

    @property
    def is_local_available(self) -> bool:
        """Check if local provider can be used (token optional but helpful)."""
        return True  # Local can work without token for some models


@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()

