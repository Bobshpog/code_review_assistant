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


def _parse_types(response_text: str) -> list[str]:
    events = [json.loads(line[6:]) for line in response_text.strip().split("\n") if line.startswith("data: ")]
    return [e["type"] for e in events]


def test_sse_ordering_tools_before_agents():
    """tools_start -> findings -> tools_complete -> agent_start -> ... -> summary"""
    mock_client = AsyncMock()
    mock_client.messages.create = AsyncMock(return_value=_mock_response("[]"))

    with patch("app.agents.ai_service.get_client", return_value=mock_client):
        response = client.post("/api/review", json={"code": "x = 1\n", "language": "python"})

    types = _parse_types(response.text)

    # First event must be tools_start
    assert types[0] == "tools_start"

    # tools_complete must come before any agent_start
    if "agent_start" in types:
        tc = types.index("tools_complete")
        as_ = types.index("agent_start")
        assert tc < as_, f"tools_complete at {tc} but agent_start at {as_}"

    # Last event must be summary
    assert types[-1] == "summary"


def test_sse_ordering_summary_is_last():
    mock_client = AsyncMock()
    mock_client.messages.create = AsyncMock(return_value=_mock_response("[]"))

    with patch("app.agents.ai_service.get_client", return_value=mock_client):
        response = client.post("/api/review", json={"code": "print('hello')\n", "language": "python"})

    types = _parse_types(response.text)
    assert types[-1] == "summary"
