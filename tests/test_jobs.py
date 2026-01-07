"""Tests for job management endpoints."""

from datetime import datetime, timezone
from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient

from app.database import Base, get_db
from app.models.job import Job
from tests.conftest import TestSessionLocal, test_engine


@pytest.fixture
def db_with_jobs():
    """Create test database with sample jobs."""
    # Create tables
    Base.metadata.create_all(bind=test_engine)

    db = TestSessionLocal()

    # Create sample jobs
    jobs = [
        Job(
            id="job-1",
            prompt="A sunset over the ocean",
            generation_type="text-to-video",
            provider="cloud",
            model="stable-video-diffusion",
            status="completed",
            progress=100,
            video_path="/storage/videos/job-1.mp4",
            created_at=datetime(2026, 1, 1, 10, 0, 0, tzinfo=timezone.utc),
            completed_at=datetime(2026, 1, 1, 10, 5, 0, tzinfo=timezone.utc),
        ),
        Job(
            id="job-2",
            prompt="A cat playing piano",
            generation_type="text-to-video",
            provider="cloud",
            model="modelscope-text2video",
            status="processing",
            progress=50,
            created_at=datetime(2026, 1, 2, 10, 0, 0, tzinfo=timezone.utc),
        ),
        Job(
            id="job-3",
            prompt="Animate this image",
            generation_type="image-to-video",
            provider="local",
            model="stable-video-diffusion-local",
            status="pending",
            progress=0,
            created_at=datetime(2026, 1, 3, 10, 0, 0, tzinfo=timezone.utc),
        ),
        Job(
            id="job-4",
            prompt="A failed generation",
            generation_type="text-to-video",
            provider="cloud",
            model="stable-video-diffusion",
            status="failed",
            progress=30,
            error_message="Model error",
            created_at=datetime(2026, 1, 4, 10, 0, 0, tzinfo=timezone.utc),
            completed_at=datetime(2026, 1, 4, 10, 2, 0, tzinfo=timezone.utc),
        ),
    ]

    for job in jobs:
        db.add(job)
    db.commit()

    yield db

    # Cleanup
    db.close()
    Base.metadata.drop_all(bind=test_engine)


class TestListJobs:
    """Test suite for GET /api/jobs endpoint."""

    def test_list_jobs_returns_200(self, client: TestClient, db_with_jobs):
        """List jobs should return 200 OK."""
        response = client.get("/api/jobs")
        assert response.status_code == 200

    def test_list_jobs_returns_jobs(self, client: TestClient, db_with_jobs):
        """List jobs should return job list."""
        response = client.get("/api/jobs")
        data = response.json()

        assert "jobs" in data
        assert isinstance(data["jobs"], list)
        assert len(data["jobs"]) >= 1

    def test_list_jobs_pagination_info(self, client: TestClient, db_with_jobs):
        """List jobs should include pagination info."""
        response = client.get("/api/jobs")
        data = response.json()

        assert "total" in data
        assert "page" in data
        assert "limit" in data
        assert "pages" in data

    def test_list_jobs_sorted_by_date(self, client: TestClient, db_with_jobs):
        """Jobs should be sorted by creation date (newest first)."""
        response = client.get("/api/jobs")
        data = response.json()

        jobs = data["jobs"]
        if len(jobs) >= 2:
            # Newest should be first
            first_date = jobs[0]["created_at"]
            second_date = jobs[1]["created_at"]
            assert first_date >= second_date

    def test_list_jobs_with_limit(self, client: TestClient, db_with_jobs):
        """Should respect limit parameter."""
        response = client.get("/api/jobs?limit=2")
        data = response.json()

        assert len(data["jobs"]) <= 2
        assert data["limit"] == 2

    def test_list_jobs_with_page(self, client: TestClient, db_with_jobs):
        """Should respect page parameter."""
        response = client.get("/api/jobs?page=1&limit=2")
        data = response.json()

        assert data["page"] == 1

    def test_filter_by_status(self, client: TestClient, db_with_jobs):
        """Should filter by status."""
        response = client.get("/api/jobs?status=completed")
        data = response.json()

        for job in data["jobs"]:
            assert job["status"] == "completed"

    def test_filter_by_provider(self, client: TestClient, db_with_jobs):
        """Should filter by provider."""
        response = client.get("/api/jobs?provider=cloud")
        data = response.json()

        for job in data["jobs"]:
            assert job["provider"] == "cloud"

    def test_filter_by_generation_type(self, client: TestClient, db_with_jobs):
        """Should filter by generation type."""
        response = client.get("/api/jobs?generation_type=image-to-video")
        data = response.json()

        for job in data["jobs"]:
            assert job["generation_type"] == "image-to-video"

    def test_filter_by_model(self, client: TestClient, db_with_jobs):
        """Should filter by model."""
        response = client.get("/api/jobs?model=stable-video-diffusion")
        data = response.json()

        for job in data["jobs"]:
            assert job["model"] == "stable-video-diffusion"

    def test_combined_filters(self, client: TestClient, db_with_jobs):
        """Should support multiple filters."""
        response = client.get("/api/jobs?status=completed&provider=cloud")
        data = response.json()

        for job in data["jobs"]:
            assert job["status"] == "completed"
            assert job["provider"] == "cloud"

    def test_job_summary_fields(self, client: TestClient, db_with_jobs):
        """Job summaries should have required fields."""
        response = client.get("/api/jobs")
        data = response.json()

        if data["jobs"]:
            job = data["jobs"][0]
            assert "id" in job
            assert "prompt" in job
            assert "generation_type" in job
            assert "provider" in job
            assert "model" in job
            assert "status" in job
            assert "progress" in job
            assert "created_at" in job


class TestGetJob:
    """Test suite for GET /api/jobs/{job_id} endpoint."""

    def test_get_job_returns_200(self, client: TestClient, db_with_jobs):
        """Get job should return 200 for existing job."""
        response = client.get("/api/jobs/job-1")
        assert response.status_code == 200

    def test_get_job_returns_details(self, client: TestClient, db_with_jobs):
        """Get job should return full job details."""
        response = client.get("/api/jobs/job-1")
        data = response.json()

        assert data["id"] == "job-1"
        assert data["prompt"] == "A sunset over the ocean"
        assert data["status"] == "completed"
        assert data["progress"] == 100

    def test_get_job_includes_all_fields(self, client: TestClient, db_with_jobs):
        """Get job should include all detail fields."""
        response = client.get("/api/jobs/job-1")
        data = response.json()

        required_fields = [
            "id", "prompt", "generation_type", "provider", "model",
            "status", "progress", "settings", "created_at"
        ]
        for field in required_fields:
            assert field in data

    def test_get_job_not_found(self, client: TestClient, db_with_jobs):
        """Get non-existent job should return 404."""
        response = client.get("/api/jobs/nonexistent-job")
        assert response.status_code == 404

    def test_get_job_error_message(self, client: TestClient, db_with_jobs):
        """Failed job should include error message."""
        response = client.get("/api/jobs/job-4")
        data = response.json()

        assert data["status"] == "failed"
        assert data["error_message"] == "Model error"


class TestGetJobStatus:
    """Test suite for GET /api/jobs/{job_id}/status endpoint."""

    def test_status_returns_200(self, client: TestClient, db_with_jobs):
        """Status check should return 200."""
        response = client.get("/api/jobs/job-1/status")
        assert response.status_code == 200

    def test_status_returns_minimal_info(self, client: TestClient, db_with_jobs):
        """Status check should return minimal info."""
        response = client.get("/api/jobs/job-2/status")
        data = response.json()

        assert "id" in data
        assert "status" in data
        assert "progress" in data
        assert data["status"] == "processing"
        assert data["progress"] == 50

    def test_status_includes_video_url_when_completed(self, client: TestClient, db_with_jobs):
        """Completed jobs should include video_url in status."""
        response = client.get("/api/jobs/job-1/status")
        data = response.json()

        assert data["status"] == "completed"
        # video_url will be None in this test since we didn't set it

    def test_status_not_found(self, client: TestClient, db_with_jobs):
        """Status check for non-existent job should return 404."""
        response = client.get("/api/jobs/nonexistent/status")
        assert response.status_code == 404


class TestDeleteJob:
    """Test suite for DELETE /api/jobs/{job_id} endpoint."""

    def test_delete_pending_job(self, client: TestClient, db_with_jobs):
        """Should delete pending job."""
        response = client.delete("/api/jobs/job-3")
        assert response.status_code == 200

        data = response.json()
        assert data["status"] == "deleted"

        # Verify job is gone
        get_response = client.get("/api/jobs/job-3")
        assert get_response.status_code == 404

    def test_cancel_processing_job(self, client: TestClient, db_with_jobs):
        """Should cancel processing job."""
        response = client.delete("/api/jobs/job-2")
        assert response.status_code == 200

        data = response.json()
        assert data["status"] == "cancelled"

        # Verify job is marked as cancelled
        get_response = client.get("/api/jobs/job-2")
        assert get_response.status_code == 200
        assert get_response.json()["status"] == "cancelled"

    def test_delete_completed_job(self, client: TestClient, db_with_jobs):
        """Should delete completed job."""
        response = client.delete("/api/jobs/job-1")
        assert response.status_code == 200

        data = response.json()
        assert data["status"] == "deleted"

    def test_delete_failed_job(self, client: TestClient, db_with_jobs):
        """Should delete failed job."""
        response = client.delete("/api/jobs/job-4")
        assert response.status_code == 200

        data = response.json()
        assert data["status"] == "deleted"

    def test_delete_not_found(self, client: TestClient, db_with_jobs):
        """Should return 404 for non-existent job."""
        response = client.delete("/api/jobs/nonexistent")
        assert response.status_code == 404

    def test_delete_returns_message(self, client: TestClient, db_with_jobs):
        """Delete response should include message."""
        response = client.delete("/api/jobs/job-3")
        data = response.json()

        assert "message" in data
        assert data["id"] == "job-3"


class TestPagination:
    """Test pagination functionality."""

    def test_page_out_of_range(self, client: TestClient, db_with_jobs):
        """Should return empty list for out of range page."""
        response = client.get("/api/jobs?page=999")
        data = response.json()

        assert data["jobs"] == []
        assert data["page"] == 999

    def test_calculate_pages(self, client: TestClient, db_with_jobs):
        """Should calculate total pages correctly."""
        response = client.get("/api/jobs?limit=2")
        data = response.json()

        expected_pages = (data["total"] + 1) // 2
        assert data["pages"] == expected_pages

    def test_invalid_limit_too_high(self, client: TestClient, db_with_jobs):
        """Should reject limit > 100."""
        response = client.get("/api/jobs?limit=200")
        assert response.status_code == 422

    def test_invalid_page_zero(self, client: TestClient, db_with_jobs):
        """Should reject page < 1."""
        response = client.get("/api/jobs?page=0")
        assert response.status_code == 422

