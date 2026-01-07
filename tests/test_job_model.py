"""Tests for Job model."""

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database import Base
from app.models.job import Job


@pytest.fixture
def db_session():
    """Create a test database session."""
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(bind=engine)
    Session = sessionmaker(bind=engine)
    session = Session()
    yield session
    session.close()


class TestJobModel:
    """Test suite for Job model."""

    def test_create_job(self, db_session):
        """Should create a job with default values."""
        job = Job(prompt="Test prompt")
        db_session.add(job)
        db_session.commit()

        assert job.id is not None
        assert len(job.id) == 36  # UUID
        assert job.prompt == "Test prompt"
        assert job.status == "pending"
        assert job.generation_type == "text-to-video"
        assert job.provider == "cloud"

    def test_job_defaults(self, db_session):
        """Should have correct default values."""
        job = Job(prompt="Test")
        db_session.add(job)
        db_session.commit()

        assert job.negative_prompt is None
        assert job.model == "stable-video-diffusion"
        assert job.progress == 0
        assert job.settings == {}
        assert job.error_message is None
        assert job.video_path is None
        assert job.video_url is None

    def test_job_with_all_fields(self, db_session):
        """Should store all fields correctly."""
        job = Job(
            prompt="A cat playing",
            negative_prompt="blurry",
            generation_type="image-to-video",
            provider="local",
            model="animatediff-local",
            status="processing",
            settings={"fps": 12, "duration": 5},
            input_image_path="/path/to/image.png",
            progress=50,
        )
        db_session.add(job)
        db_session.commit()

        # Retrieve and verify
        retrieved = db_session.query(Job).filter(Job.id == job.id).first()

        assert retrieved.prompt == "A cat playing"
        assert retrieved.negative_prompt == "blurry"
        assert retrieved.generation_type == "image-to-video"
        assert retrieved.provider == "local"
        assert retrieved.model == "animatediff-local"
        assert retrieved.status == "processing"
        assert retrieved.settings == {"fps": 12, "duration": 5}
        assert retrieved.input_image_path == "/path/to/image.png"
        assert retrieved.progress == 50

    def test_job_to_dict(self, db_session):
        """Should convert to dictionary correctly."""
        job = Job(prompt="Test prompt")
        db_session.add(job)
        db_session.commit()

        job_dict = job.to_dict()

        assert job_dict["id"] == job.id
        assert job_dict["prompt"] == "Test prompt"
        assert job_dict["status"] == "pending"
        assert "created_at" in job_dict

    def test_job_timestamps(self, db_session):
        """Should set timestamps correctly."""
        job = Job(prompt="Test")
        db_session.add(job)
        db_session.commit()

        assert job.created_at is not None
        assert job.started_at is None
        assert job.completed_at is None

    def test_job_status_update(self, db_session):
        """Should update status correctly."""
        job = Job(prompt="Test")
        db_session.add(job)
        db_session.commit()

        job.status = "processing"
        job.progress = 50
        db_session.commit()

        retrieved = db_session.query(Job).filter(Job.id == job.id).first()
        assert retrieved.status == "processing"
        assert retrieved.progress == 50

    def test_job_repr(self, db_session):
        """Should have meaningful repr."""
        job = Job(prompt="Test", status="processing", generation_type="text-to-video")
        db_session.add(job)
        db_session.commit()

        repr_str = repr(job)
        assert "Job" in repr_str
        assert "processing" in repr_str
        assert "text-to-video" in repr_str

    def test_query_by_status(self, db_session):
        """Should be able to query by status."""
        job1 = Job(prompt="Test 1", status="pending")
        job2 = Job(prompt="Test 2", status="processing")
        job3 = Job(prompt="Test 3", status="completed")

        db_session.add_all([job1, job2, job3])
        db_session.commit()

        pending_jobs = db_session.query(Job).filter(Job.status == "pending").all()
        assert len(pending_jobs) == 1
        assert pending_jobs[0].prompt == "Test 1"

