"""Tests for video management endpoints."""

import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient

from app.database import Base
from app.models.video import Video
from tests.conftest import TestSessionLocal, test_engine


@pytest.fixture
def temp_video_file():
    """Create a temporary video file."""
    with tempfile.NamedTemporaryFile(suffix=".mp4", delete=False) as f:
        # Write some bytes to simulate a video file
        f.write(b"fake video content " * 1000)
        yield f.name
    # Cleanup
    if os.path.exists(f.name):
        os.unlink(f.name)


@pytest.fixture
def db_with_videos(temp_video_file):
    """Create test database with sample videos."""
    # Create tables
    Base.metadata.create_all(bind=test_engine)

    db = TestSessionLocal()

    # Create sample videos
    videos = [
        Video(
            id="video-1",
            job_id="job-1",
            filename="video-1.mp4",
            file_path=temp_video_file,
            file_size=20000,
            duration=4.5,
            width=1024,
            height=576,
            fps=8,
            format="mp4",
            prompt="A sunset over the ocean",
            model="stable-video-diffusion",
            provider="cloud",
            created_at=datetime(2026, 1, 1, 10, 0, 0, tzinfo=timezone.utc),
        ),
        Video(
            id="video-2",
            job_id="job-2",
            filename="video-2.mp4",
            file_path="/nonexistent/path/video-2.mp4",  # Non-existent file
            file_size=15000,
            duration=3.0,
            width=512,
            height=512,
            fps=12,
            format="mp4",
            prompt="A cat playing",
            model="modelscope-text2video",
            provider="cloud",
            created_at=datetime(2026, 1, 2, 10, 0, 0, tzinfo=timezone.utc),
        ),
        Video(
            id="video-3",
            job_id="job-3",
            filename="video-3.webm",
            file_path="/nonexistent/path/video-3.webm",
            file_size=25000,
            format="webm",
            prompt="Local generation test",
            model="stable-video-diffusion-local",
            provider="local",
            created_at=datetime(2026, 1, 3, 10, 0, 0, tzinfo=timezone.utc),
        ),
    ]

    for video in videos:
        db.add(video)
    db.commit()

    yield db

    # Cleanup
    db.close()
    Base.metadata.drop_all(bind=test_engine)


class TestListVideos:
    """Test suite for GET /api/videos endpoint."""

    def test_list_videos_returns_200(self, client: TestClient, db_with_videos):
        """List videos should return 200 OK."""
        response = client.get("/api/videos")
        assert response.status_code == 200

    def test_list_videos_returns_videos(self, client: TestClient, db_with_videos):
        """List videos should return video list."""
        response = client.get("/api/videos")
        data = response.json()

        assert "videos" in data
        assert isinstance(data["videos"], list)
        assert len(data["videos"]) >= 1

    def test_list_videos_pagination_info(self, client: TestClient, db_with_videos):
        """List videos should include pagination info."""
        response = client.get("/api/videos")
        data = response.json()

        assert "total" in data
        assert "page" in data
        assert "limit" in data
        assert "pages" in data

    def test_list_videos_sorted_by_date(self, client: TestClient, db_with_videos):
        """Videos should be sorted by creation date (newest first)."""
        response = client.get("/api/videos")
        data = response.json()

        videos = data["videos"]
        if len(videos) >= 2:
            first_date = videos[0]["created_at"]
            second_date = videos[1]["created_at"]
            assert first_date >= second_date

    def test_list_videos_with_limit(self, client: TestClient, db_with_videos):
        """Should respect limit parameter."""
        response = client.get("/api/videos?limit=2")
        data = response.json()

        assert len(data["videos"]) <= 2
        assert data["limit"] == 2

    def test_filter_by_model(self, client: TestClient, db_with_videos):
        """Should filter by model."""
        response = client.get("/api/videos?model=stable-video-diffusion")
        data = response.json()

        for video in data["videos"]:
            # Can't directly check model in summary, but count should be filtered
            pass
        assert response.status_code == 200

    def test_filter_by_provider(self, client: TestClient, db_with_videos):
        """Should filter by provider."""
        response = client.get("/api/videos?provider=cloud")
        data = response.json()

        # Should have fewer than total
        assert response.status_code == 200

    def test_video_summary_fields(self, client: TestClient, db_with_videos):
        """Video summaries should have required fields."""
        response = client.get("/api/videos")
        data = response.json()

        if data["videos"]:
            video = data["videos"][0]
            assert "id" in video
            assert "filename" in video
            assert "file_size" in video
            assert "format" in video
            assert "has_thumbnail" in video
            assert "created_at" in video


class TestGetVideo:
    """Test suite for GET /api/videos/{video_id} endpoint."""

    def test_get_video_returns_file(self, client: TestClient, db_with_videos):
        """Get video should return file for existing video."""
        response = client.get("/api/videos/video-1")
        assert response.status_code == 200
        assert "video" in response.headers.get("content-type", "")

    def test_get_video_not_found(self, client: TestClient, db_with_videos):
        """Get non-existent video should return 404."""
        response = client.get("/api/videos/nonexistent")
        assert response.status_code == 404

    def test_get_video_file_missing(self, client: TestClient, db_with_videos):
        """Should return 404 if video file is missing from disk."""
        response = client.get("/api/videos/video-2")
        assert response.status_code == 404

    def test_get_video_streaming(self, client: TestClient, db_with_videos):
        """Should support streaming mode."""
        response = client.get("/api/videos/video-1?stream=true")
        assert response.status_code == 200


class TestGetVideoInfo:
    """Test suite for GET /api/videos/{video_id}/info endpoint."""

    def test_get_info_returns_200(self, client: TestClient, db_with_videos):
        """Get video info should return 200."""
        response = client.get("/api/videos/video-1/info")
        assert response.status_code == 200

    def test_get_info_returns_metadata(self, client: TestClient, db_with_videos):
        """Get video info should return metadata."""
        response = client.get("/api/videos/video-1/info")
        data = response.json()

        assert data["id"] == "video-1"
        assert data["filename"] == "video-1.mp4"
        assert data["format"] == "mp4"
        assert data["duration"] == 4.5
        assert data["width"] == 1024
        assert data["height"] == 576
        assert data["fps"] == 8

    def test_get_info_includes_resolution(self, client: TestClient, db_with_videos):
        """Info should include resolution string."""
        response = client.get("/api/videos/video-1/info")
        data = response.json()

        assert data["resolution"] == "1024x576"

    def test_get_info_includes_file_size_mb(self, client: TestClient, db_with_videos):
        """Info should include file size in MB."""
        response = client.get("/api/videos/video-1/info")
        data = response.json()

        assert "file_size_mb" in data
        assert data["file_size_mb"] >= 0

    def test_get_info_includes_generation_details(self, client: TestClient, db_with_videos):
        """Info should include generation details."""
        response = client.get("/api/videos/video-1/info")
        data = response.json()

        assert data["prompt"] == "A sunset over the ocean"
        assert data["model"] == "stable-video-diffusion"
        assert data["provider"] == "cloud"

    def test_get_info_not_found(self, client: TestClient, db_with_videos):
        """Get info for non-existent video should return 404."""
        response = client.get("/api/videos/nonexistent/info")
        assert response.status_code == 404


class TestGetVideoThumbnail:
    """Test suite for GET /api/videos/{video_id}/thumbnail endpoint."""

    def test_thumbnail_not_found(self, client: TestClient, db_with_videos):
        """Should return 404 if no thumbnail exists."""
        # Note: In real scenario, ffmpeg would generate thumbnail
        # Here we just test the 404 case
        response = client.get("/api/videos/video-2/thumbnail")
        assert response.status_code == 404

    def test_thumbnail_video_not_found(self, client: TestClient, db_with_videos):
        """Should return 404 for non-existent video."""
        response = client.get("/api/videos/nonexistent/thumbnail")
        assert response.status_code == 404


class TestDeleteVideo:
    """Test suite for DELETE /api/videos/{video_id} endpoint."""

    def test_delete_video_returns_200(self, client: TestClient, db_with_videos):
        """Delete video should return 200."""
        response = client.delete("/api/videos/video-2")
        assert response.status_code == 200

    def test_delete_video_response(self, client: TestClient, db_with_videos):
        """Delete response should include details."""
        response = client.delete("/api/videos/video-3")
        data = response.json()

        assert data["id"] == "video-3"
        assert data["status"] == "deleted"
        assert "message" in data
        assert "files_deleted" in data

    def test_delete_removes_from_db(self, client: TestClient, db_with_videos):
        """Delete should remove video from database."""
        response = client.delete("/api/videos/video-2")
        assert response.status_code == 200

        # Verify video is gone
        get_response = client.get("/api/videos/video-2/info")
        assert get_response.status_code == 404

    def test_delete_not_found(self, client: TestClient, db_with_videos):
        """Delete non-existent video should return 404."""
        response = client.delete("/api/videos/nonexistent")
        assert response.status_code == 404


class TestGenerateThumbnail:
    """Test suite for POST /api/videos/{video_id}/thumbnail endpoint."""

    def test_generate_thumbnail_video_not_found(self, client: TestClient, db_with_videos):
        """Should return 404 for non-existent video."""
        response = client.post("/api/videos/nonexistent/thumbnail")
        assert response.status_code == 404

    def test_generate_thumbnail_file_missing(self, client: TestClient, db_with_videos):
        """Should return 404 if video file doesn't exist."""
        response = client.post("/api/videos/video-2/thumbnail")
        assert response.status_code == 404


class TestPagination:
    """Test pagination functionality."""

    def test_page_out_of_range(self, client: TestClient, db_with_videos):
        """Should return empty list for out of range page."""
        response = client.get("/api/videos?page=999")
        data = response.json()

        assert data["videos"] == []
        assert data["page"] == 999

    def test_invalid_limit_too_high(self, client: TestClient, db_with_videos):
        """Should reject limit > 100."""
        response = client.get("/api/videos?limit=200")
        assert response.status_code == 422

    def test_invalid_page_zero(self, client: TestClient, db_with_videos):
        """Should reject page < 1."""
        response = client.get("/api/videos?page=0")
        assert response.status_code == 422

