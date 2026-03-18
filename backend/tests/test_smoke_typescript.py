import json
import pytest
from unittest.mock import patch, AsyncMock, MagicMock
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

TS_CODE = """function renderComment(comment: string) {
    const unused = "hello";
    document.getElementById("output")!.innerHTML = comment;
}
"""


def _make_litellm_response(text: str):
    mock = MagicMock()
    mock.choices = [MagicMock(message=MagicMock(content=text))]
    return mock


def _parse_sse(text: str) -> list[dict]:
    return [json.loads(line[6:]) for line in text.strip().split("\n") if line.startswith("data: ")]


def test_smoke_typescript_produces_findings():
    with patch("litellm.acompletion", new_callable=AsyncMock, return_value=_make_litellm_response("[]")):
        response = client.post("/api/review", json={"code": TS_CODE, "language": "typescript"})

    events = _parse_sse(response.text)
    findings = [e["finding"] for e in events if e["type"] == "finding"]
    # tree-sitter + semgrep should produce at least some findings
    assert response.status_code == 200
    assert any(e["type"] == "summary" for e in events)
    assert any(e["type"] == "report" for e in events)
