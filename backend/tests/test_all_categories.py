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


def _parse_findings(response_text: str) -> list[dict]:
    events = [json.loads(line[6:]) for line in response_text.strip().split("\n") if line.startswith("data: ")]
    return [e["finding"] for e in events if e["type"] == "finding"]


MOCK_AI_FINDINGS = json.dumps([
    {"category": "security", "severity": "critical", "title": "Security issue", "description": "d", "suggestion": "s", "line_start": 1, "line_end": 1},
    {"category": "performance", "severity": "warning", "title": "Perf issue", "description": "d", "suggestion": "s", "line_start": 1, "line_end": 1},
    {"category": "logic", "severity": "warning", "title": "Logic issue", "description": "d", "suggestion": "s", "line_start": 1, "line_end": 1},
    {"category": "style", "severity": "info", "title": "Style issue", "description": "d", "suggestion": "s", "line_start": 1, "line_end": 1},
])


def test_all_four_categories_present():
    """Across a review, all 4 feedback categories must be represented (FC-1 through FC-4)."""
    mock_client = AsyncMock()
    mock_client.messages.create = AsyncMock(return_value=_mock_response(MOCK_AI_FINDINGS))

    with patch("app.agents.ai_service.get_client", return_value=mock_client):
        response = client.post("/api/review", json={
            "code": "def foo(x):\n    return eval(x)\n",
            "language": "python",
        })

    findings = _parse_findings(response.text)
    categories = {f["category"] for f in findings}

    # With tool findings + AI mock, we should have all 4 categories
    # (tools produce security/style/performance, AI mock adds all 4)
    assert "security" in categories, f"Missing security. Got: {categories}"
    assert "performance" in categories, f"Missing performance. Got: {categories}"
    assert "logic" in categories, f"Missing logic. Got: {categories}"
    assert "style" in categories, f"Missing style. Got: {categories}"
