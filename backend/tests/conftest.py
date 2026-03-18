import pytest
from unittest.mock import MagicMock, AsyncMock, patch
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


def make_litellm_response(text: str):
    """Create a mock litellm/OpenAI ChatCompletion response."""
    mock = MagicMock()
    mock.choices = [MagicMock(message=MagicMock(content=text))]
    return mock


def mock_litellm(return_text: str = "[]"):
    """Patch litellm.acompletion to return a fixed response."""
    response = make_litellm_response(return_text)
    return patch("litellm.acompletion", new_callable=AsyncMock, return_value=response)
