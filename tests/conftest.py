"""Pytest configuration and fixtures."""

import os

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.config import Settings, get_settings
from app.database import Base, get_db
from app.main import app


# Use in-memory database for faster tests
TEST_DATABASE_URL = "sqlite:///./test_ai_video.db"

# Create test engine
test_engine = create_engine(
    TEST_DATABASE_URL,
    connect_args={"check_same_thread": False},
)
TestSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)


def get_test_settings() -> Settings:
    """Override settings for testing."""
    return Settings(
        debug=True,
        database_url=TEST_DATABASE_URL,
        redis_url="redis://localhost:6379/0",
        replicate_api_token="test_token_123",
        default_provider="cloud",
    )


def get_no_cloud_settings() -> Settings:
    """Settings without cloud configured."""
    return Settings(
        debug=True,
        database_url=TEST_DATABASE_URL,
        redis_url="redis://localhost:6379/0",
        replicate_api_token="",  # No token
        default_provider="local",
    )


def override_get_db():
    """Override database dependency for tests."""
    db = TestSessionLocal()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture(scope="session", autouse=True)
def setup_test_db():
    """Setup test database once per session."""
    # Import models to register them
    from app.models import job  # noqa: F401

    # Create tables
    Base.metadata.create_all(bind=test_engine)
    yield
    # Cleanup
    Base.metadata.drop_all(bind=test_engine)
    # Remove test database file
    if os.path.exists("./test_ai_video.db"):
        try:
            os.remove("./test_ai_video.db")
        except Exception:
            pass


@pytest.fixture
def client() -> TestClient:
    """Create a test client with overridden settings."""
    app.dependency_overrides[get_settings] = get_test_settings
    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture
def client_no_cloud() -> TestClient:
    """Create a test client without cloud provider configured."""
    app.dependency_overrides[get_settings] = get_no_cloud_settings
    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()

