"""Tests for Video model."""

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database import Base
from app.models.video import Video


@pytest.fixture
def db_session():
    """Create a test database session."""
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(bind=engine)
    Session = sessionmaker(bind=engine)
    session = Session()
    yield session
    session.close()


class TestVideoModel:
    """Test suite for Video model."""

    def test_create_video(self, db_session):
        """Should create a video with required fields."""
        video = Video(
            filename="test.mp4",
            file_path="/storage/videos/test.mp4",
            file_size=10000,
        )
        db_session.add(video)
        db_session.commit()

        assert video.id is not None
        assert len(video.id) == 36  # UUID
        assert video.filename == "test.mp4"
        assert video.format == "mp4"

    def test_video_defaults(self, db_session):
        """Should have correct default values."""
        video = Video(
            filename="test.mp4",
            file_path="/storage/test.mp4",
            file_size=5000,
        )
        db_session.add(video)
        db_session.commit()

        assert video.format == "mp4"
        assert video.thumbnail_path is None
        assert video.duration is None
        assert video.width is None
        assert video.height is None
        assert video.fps is None
        assert video.prompt is None

    def test_video_with_all_fields(self, db_session):
        """Should store all fields correctly."""
        video = Video(
            job_id="job-123",
            filename="full_video.mp4",
            file_path="/storage/videos/full_video.mp4",
            thumbnail_path="/storage/thumbnails/full_video.jpg",
            file_size=50000,
            duration=10.5,
            width=1920,
            height=1080,
            fps=30,
            format="mp4",
            prompt="A beautiful sunset",
            model="stable-video-diffusion",
            provider="cloud",
        )
        db_session.add(video)
        db_session.commit()

        # Retrieve and verify
        retrieved = db_session.query(Video).filter(Video.id == video.id).first()

        assert retrieved.job_id == "job-123"
        assert retrieved.duration == 10.5
        assert retrieved.width == 1920
        assert retrieved.height == 1080
        assert retrieved.fps == 30
        assert retrieved.prompt == "A beautiful sunset"
        assert retrieved.model == "stable-video-diffusion"
        assert retrieved.provider == "cloud"

    def test_video_to_dict(self, db_session):
        """Should convert to dictionary correctly."""
        video = Video(
            filename="test.mp4",
            file_path="/storage/test.mp4",
            file_size=1000,
        )
        db_session.add(video)
        db_session.commit()

        video_dict = video.to_dict()

        assert video_dict["id"] == video.id
        assert video_dict["filename"] == "test.mp4"
        assert "created_at" in video_dict

    def test_video_timestamps(self, db_session):
        """Should set timestamps correctly."""
        video = Video(
            filename="test.mp4",
            file_path="/storage/test.mp4",
            file_size=1000,
        )
        db_session.add(video)
        db_session.commit()

        assert video.created_at is not None

    def test_video_repr(self, db_session):
        """Should have meaningful repr."""
        video = Video(
            filename="test.mp4",
            file_path="/storage/test.mp4",
            file_size=1000,
            format="mp4",
        )
        db_session.add(video)
        db_session.commit()

        repr_str = repr(video)
        assert "Video" in repr_str
        assert "mp4" in repr_str
        assert "test.mp4" in repr_str

    def test_query_by_provider(self, db_session):
        """Should be able to query by provider."""
        v1 = Video(filename="v1.mp4", file_path="/v1.mp4", file_size=100, provider="cloud")
        v2 = Video(filename="v2.mp4", file_path="/v2.mp4", file_size=100, provider="local")
        v3 = Video(filename="v3.mp4", file_path="/v3.mp4", file_size=100, provider="cloud")

        db_session.add_all([v1, v2, v3])
        db_session.commit()

        cloud_videos = db_session.query(Video).filter(Video.provider == "cloud").all()
        assert len(cloud_videos) == 2

    def test_query_by_model(self, db_session):
        """Should be able to query by model."""
        v1 = Video(filename="v1.mp4", file_path="/v1.mp4", file_size=100, model="svd")
        v2 = Video(filename="v2.mp4", file_path="/v2.mp4", file_size=100, model="modelscope")

        db_session.add_all([v1, v2])
        db_session.commit()

        svd_videos = db_session.query(Video).filter(Video.model == "svd").all()
        assert len(svd_videos) == 1

