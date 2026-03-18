import json
import pytest
from unittest.mock import patch, AsyncMock, MagicMock
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def _mock_response(text: str):
    mock = MagicMock()
    mock.content = [MagicMock(text=text)]
    return mock


def _parse_sse(text: str) -> list[dict]:
    return [json.loads(line[6:]) for line in text.strip().split("\n") if line.startswith("data: ")]


def test_claude_unavailable_still_returns_tool_findings():
    """If LLM fails, tool findings are still delivered."""
    mock_client = AsyncMock()
    mock_client.messages.create = AsyncMock(side_effect=RuntimeError("API unavailable"))

    with patch("app.agents.ai_service.get_client", return_value=mock_client):
        response = client.post("/api/review", json={
            "code": "import os\nx = 1\n",
            "language": "python",
        })

    assert response.status_code == 200
    events = _parse_sse(response.text)
    types = [e["type"] for e in events]

    # Should have tool findings even though LLM failed
    assert "tools_start" in types
    assert "tools_complete" in types
    # LLM failures are handled gracefully (individual reviewers return "[]"),
    # so we may get an "error" event OR the pipeline degrades silently.
    # Either way, summary must still be produced.
    assert types[-1] == "summary"

    # Tool findings should still be present (ruff catches unused import)
    findings = [e["finding"] for e in events if e["type"] == "finding"]
    assert len(findings) >= 1, "Expected at least one tool finding despite LLM failure"


def test_invalid_python_syntax_produces_syntax_finding():
    """Invalid syntax should produce a syntax-category finding (AI-1)."""
    mock_client = AsyncMock()
    mock_client.messages.create = AsyncMock(return_value=_mock_response("[]"))

    with patch("app.agents.ai_service.get_client", return_value=mock_client):
        response = client.post("/api/review", json={
            "code": "def foo(",
            "language": "python",
        })

    events = _parse_sse(response.text)
    findings = [e["finding"] for e in events if e["type"] == "finding"]
    syntax = [f for f in findings if f["category"] == "syntax"]
    assert len(syntax) >= 1, f"Expected syntax finding, got categories: {[f['category'] for f in findings]}"
