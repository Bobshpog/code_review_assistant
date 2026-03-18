import pytest
from fastapi.testclient import TestClient
from app.main import app, limiter


@pytest.fixture(autouse=True)
def reset_rate_limiter():
    """Disable rate limiting during tests to avoid 429 across test suite."""
    limiter.enabled = False
    yield
    limiter.enabled = True


@pytest.fixture
def client():
    return TestClient(app)
