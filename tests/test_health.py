"""Tests for health check endpoint."""

import pytest
from fastapi.testclient import TestClient


class TestHealthEndpoint:
    """Test suite for GET /health endpoint."""

    def test_health_returns_200(self, client: TestClient):
        """Health endpoint should return 200 OK."""
        response = client.get("/health")
        assert response.status_code == 200

    def test_health_returns_healthy_status(self, client: TestClient):
        """Health endpoint should return healthy status."""
        response = client.get("/health")
        data = response.json()

        assert data["status"] == "healthy"

    def test_health_includes_timestamp(self, client: TestClient):
        """Health endpoint should include a timestamp."""
        response = client.get("/health")
        data = response.json()

        assert "timestamp" in data
        assert data["timestamp"] is not None

    def test_health_includes_version(self, client: TestClient):
        """Health endpoint should include API version."""
        response = client.get("/health")
        data = response.json()

        assert "version" in data
        assert data["version"] == "0.1.0"

    def test_health_includes_services(self, client: TestClient):
        """Health endpoint should include service statuses."""
        response = client.get("/health")
        data = response.json()

        assert "services" in data
        services = data["services"]

        # Should have redis, cloud_provider, and local_provider
        assert "redis" in services
        assert "cloud_provider" in services
        assert "local_provider" in services

    def test_health_cloud_provider_configured(self, client: TestClient):
        """Cloud provider should show as configured when token is set."""
        response = client.get("/health")
        data = response.json()

        cloud_status = data["services"]["cloud_provider"]
        assert cloud_status["status"] == "configured"

    def test_health_cloud_provider_not_configured(self, client_no_cloud: TestClient):
        """Cloud provider should show as not configured when token is missing."""
        response = client_no_cloud.get("/health")
        data = response.json()

        cloud_status = data["services"]["cloud_provider"]
        assert cloud_status["status"] == "not_configured"

    def test_health_local_provider_available(self, client: TestClient):
        """Local provider should always show as available."""
        response = client.get("/health")
        data = response.json()

        local_status = data["services"]["local_provider"]
        assert local_status["status"] == "available"


class TestRootEndpoint:
    """Test suite for root endpoint."""

    def test_root_returns_200(self, client: TestClient):
        """Root endpoint should return 200 OK."""
        response = client.get("/")
        assert response.status_code == 200

    def test_root_includes_links(self, client: TestClient):
        """Root endpoint should include useful links."""
        response = client.get("/")
        data = response.json()

        assert "docs" in data
        assert "health" in data
        assert "config" in data

