"""Celery application configuration."""

from celery import Celery

from app.config import get_settings

settings = get_settings()

# Create Celery app
celery_app = Celery(
    "ai_video_generator",
    broker=settings.redis_url,
    backend=settings.redis_url,
    include=["app.tasks.video_tasks"],
)

# Celery configuration
celery_app.conf.update(
    # Task settings
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    # Task execution settings
    task_acks_late=True,
    task_reject_on_worker_lost=True,
    # Worker settings
    worker_prefetch_multiplier=1,  # One task at a time for GPU-intensive work
    worker_concurrency=1,  # Single worker for video generation
    # Result settings
    result_expires=86400,  # 24 hours
    # Task routing
    task_routes={
        "app.tasks.video_tasks.generate_text_to_video": {"queue": "video_generation"},
        "app.tasks.video_tasks.generate_image_to_video": {"queue": "video_generation"},
        "app.tasks.video_tasks.*": {"queue": "video_generation"},
    },
    # Default queue
    task_default_queue="default",
)

