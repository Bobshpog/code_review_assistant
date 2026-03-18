import json
import pytest
from unittest.mock import patch, AsyncMock, MagicMock
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def _make_litellm_response(text: str):
    mock = MagicMock()
    mock.choices = [MagicMock(message=MagicMock(content=text))]
    return mock


def _parse_types(response_text: str) -> list[str]:
    events = [json.loads(line[6:]) for line in response_text.strip().split("\n") if line.startswith("data: ")]
    return [e["type"] for e in events]


def test_sse_ordering_tools_before_agents():
    """tools_start -> findings -> tools_complete -> agent_start -> ... -> summary"""
    with patch("litellm.acompletion", new_callable=AsyncMock, return_value=_make_litellm_response("[]")):
        response = client.post("/api/review", json={"code": "x = 1\n", "language": "python"})

    types = _parse_types(response.text)

    # First event must be tools_start
    assert types[0] == "tools_start"

    # tools_complete must come before any agent_start
    if "agent_start" in types:
        tc = types.index("tools_complete")
        as_ = types.index("agent_start")
        assert tc < as_, f"tools_complete at {tc} but agent_start at {as_}"

    # Summary must be present (no longer last due to report aggregator)
    assert "summary" in types
    # Report event must be present
    assert "report" in types
    # Last event must be agent_complete
    assert types[-1] == "agent_complete"


def test_sse_ordering_summary_is_last():
    with patch("litellm.acompletion", new_callable=AsyncMock, return_value=_make_litellm_response("[]")):
        response = client.post("/api/review", json={"code": "print('hello')\n", "language": "python"})

    types = _parse_types(response.text)
    # Summary must be present (no longer last due to report aggregator)
    assert "summary" in types
    # Report event must be present
    assert "report" in types
    # Last event must be agent_complete
    assert types[-1] == "agent_complete"
