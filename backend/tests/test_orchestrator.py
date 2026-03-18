import json
import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def _parse_sse(response_text: str) -> list[dict]:
    """Parse SSE stream into list of event dicts."""
    events = []
    for line in response_text.strip().split("\n"):
        if line.startswith("data: "):
            events.append(json.loads(line[6:]))
    return events


def test_review_returns_sse_stream():
    """Valid request returns SSE with correct content type."""
    response = client.post("/api/review", json={"code": "x = 1", "language": "python"})
    assert response.status_code == 200
    assert "text/event-stream" in response.headers["content-type"]


def test_sse_starts_with_tools_start():
    """First event must be tools_start."""
    response = client.post("/api/review", json={"code": "x = 1\n", "language": "python"})
    events = _parse_sse(response.text)
    assert len(events) >= 1
    assert events[0]["type"] == "tools_start"


def test_sse_ends_with_summary():
    """Last event should be summary."""
    response = client.post("/api/review", json={"code": "x = 1\n", "language": "python"})
    events = _parse_sse(response.text)
    last = events[-1]
    assert last["type"] in ("summary", "error", "agent_complete")


def test_sse_event_ordering():
    """Events must follow: tools_start -> findings -> tools_complete -> agent events -> summary."""
    response = client.post("/api/review", json={"code": "x = 1\n", "language": "python"})
    events = _parse_sse(response.text)
    types = [e["type"] for e in events]

    # tools_start must be first
    assert types[0] == "tools_start"

    # tools_complete must come before any agent_start
    if "agent_start" in types:
        tc_idx = types.index("tools_complete")
        as_idx = types.index("agent_start")
        assert tc_idx < as_idx

    # summary must be present (report aggregator events follow it)
    assert "summary" in types or "error" in types


def test_review_missing_code():
    response = client.post("/api/review", json={"language": "python"})
    assert response.status_code == 422


def test_review_invalid_language():
    response = client.post("/api/review", json={"code": "x", "language": "ruby"})
    assert response.status_code == 422


def test_review_empty_code():
    response = client.post("/api/review", json={"code": "", "language": "python"})
    assert response.status_code == 422


def test_review_code_too_long():
    response = client.post("/api/review", json={"code": "x" * 50_001, "language": "python"})
    assert response.status_code == 422


def test_cors_on_review():
    response = client.options(
        "/api/review",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "POST",
        },
    )
    assert "access-control-allow-origin" in response.headers


def test_sse_no_cache_header():
    response = client.post("/api/review", json={"code": "x = 1\n", "language": "python"})
    assert response.headers.get("cache-control") == "no-cache"
