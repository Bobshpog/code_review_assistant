import json
import pytest
from unittest.mock import patch, AsyncMock, MagicMock
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

JAVA_CODE = """public class FileProcessor {
    public java.util.List<String> readFile(String path) throws Exception {
        java.io.FileInputStream fis = new java.io.FileInputStream(path);
        java.io.BufferedReader reader = new java.io.BufferedReader(new java.io.InputStreamReader(fis));
        java.util.List<String> lines = new java.util.ArrayList<>();
        String line;
        while ((line = reader.readLine()) != null) {
            lines.add(line);
        }
        return lines;
    }
}
"""


def _make_litellm_response(text: str):
    mock = MagicMock()
    mock.choices = [MagicMock(message=MagicMock(content=text))]
    return mock


def _parse_sse(text: str) -> list[dict]:
    return [json.loads(line[6:]) for line in text.strip().split("\n") if line.startswith("data: ")]


def test_smoke_java_produces_findings():
    with patch("litellm.acompletion", new_callable=AsyncMock, return_value=_make_litellm_response("[]")):
        response = client.post("/api/review", json={"code": JAVA_CODE, "language": "java"})

    events = _parse_sse(response.text)
    assert response.status_code == 200
    assert any(e["type"] == "summary" for e in events)
    assert any(e["type"] == "report" for e in events)
