import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_valid_request_returns_sse():
    response = client.post("/api/review", json={"code": "x = 1\n", "language": "python"})
    assert response.status_code == 200
    assert "text/event-stream" in response.headers["content-type"]


def test_missing_code_422():
    response = client.post("/api/review", json={"language": "python"})
    assert response.status_code == 422


def test_invalid_language_422():
    response = client.post("/api/review", json={"code": "x", "language": "ruby"})
    assert response.status_code == 422


def test_code_too_long_422():
    response = client.post("/api/review", json={"code": "x" * 50_001, "language": "python"})
    assert response.status_code == 422


def test_empty_code_422():
    response = client.post("/api/review", json={"code": "", "language": "python"})
    assert response.status_code == 422


def test_cors_allows_frontend():
    response = client.options(
        "/api/review",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "POST",
        },
    )
    assert response.headers.get("access-control-allow-origin") == "http://localhost:5173"


def test_sse_no_cache_header():
    response = client.post("/api/review", json={"code": "x = 1\n", "language": "python"})
    assert response.headers.get("cache-control") == "no-cache"
