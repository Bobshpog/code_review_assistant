import json
import pytest
from unittest.mock import patch, AsyncMock, MagicMock
from fastapi.testclient import TestClient
from pathlib import Path
from app.main import app

client = TestClient(app)

# Mock LLM response with realistic findings
MOCK_SECURITY_RESPONSE = json.dumps([
    {
        "category": "security",
        "severity": "critical",
        "title": "SQL injection via string concatenation",
        "description": "Building SQL queries with string concatenation allows attackers to inject arbitrary SQL.",
        "line_start": 2,
        "line_end": 2,
        "suggestion": "Use parameterized queries with placeholders",
        "fixed_code": "cursor.execute('SELECT * FROM users WHERE id = ?', (user_id,))"
    }
])

MOCK_PERF_RESPONSE = json.dumps([
    {
        "category": "performance",
        "severity": "info",
        "title": "Consider using fetchone() for single user lookup",
        "description": "fetchall() loads all matching rows into memory. Use fetchone() if expecting a single result.",
        "line_start": 4,
        "line_end": 4,
        "suggestion": "Replace fetchall() with fetchone()",
        "fixed_code": "return cursor.fetchone()"
    }
])

MOCK_QUALITY_RESPONSE = json.dumps([
    {
        "category": "style",
        "severity": "info",
        "title": "Missing type hints on function parameters",
        "description": "Function get_user_data lacks type annotations for parameters and return type.",
        "line_start": 1,
        "line_end": 1,
        "suggestion": "Add type hints: def get_user_data(user_id: int) -> list[dict]:",
        "fixed_code": "def get_user_data(user_id: int) -> list[dict]:"
    }
])


def _mock_response(text: str):
    mock = MagicMock()
    mock.content = [MagicMock(text=text)]
    return mock


def _parse_sse(text: str) -> list[dict]:
    events = []
    for line in text.strip().split("\n"):
        if line.startswith("data: "):
            events.append(json.loads(line[6:]))
    return events


PYTHON_CODE = Path(__file__).parent.parent / "test_cases" / "python_sql_injection.py"


@pytest.fixture
def python_code():
    return PYTHON_CODE.read_text()


def test_smoke_python_produces_findings(python_code):
    """Submit the PDF example and verify structured findings are returned."""
    call_count = 0

    async def mock_create(**kwargs):
        nonlocal call_count
        call_count += 1
        responses = [MOCK_SECURITY_RESPONSE, MOCK_PERF_RESPONSE, MOCK_QUALITY_RESPONSE]
        return _mock_response(responses[(call_count - 1) % 3])

    mock_client = AsyncMock()
    mock_client.messages.create = mock_create

    with patch("app.agents.ai_service.get_client", return_value=mock_client):
        response = client.post("/api/review", json={"code": python_code, "language": "python"})

    assert response.status_code == 200
    events = _parse_sse(response.text)
    findings = [e["finding"] for e in events if e["type"] == "finding"]

    # Must have at least 1 finding
    assert len(findings) >= 1

    # Check categories present
    categories = {f["category"] for f in findings}
    assert "security" in categories or any("sql" in f["title"].lower() for f in findings)


def test_smoke_python_findings_have_suggestions(python_code):
    """Every finding must have a non-empty suggestion (AI-5)."""
    call_count = 0

    async def mock_create(**kwargs):
        nonlocal call_count
        call_count += 1
        responses = [MOCK_SECURITY_RESPONSE, MOCK_PERF_RESPONSE, MOCK_QUALITY_RESPONSE]
        return _mock_response(responses[(call_count - 1) % 3])

    mock_client = AsyncMock()
    mock_client.messages.create = mock_create

    with patch("app.agents.ai_service.get_client", return_value=mock_client):
        response = client.post("/api/review", json={"code": python_code, "language": "python"})

    events = _parse_sse(response.text)
    findings = [e["finding"] for e in events if e["type"] == "finding"]

    for f in findings:
        assert f.get("suggestion"), f"Finding '{f.get('title')}' has empty suggestion"
        assert f.get("description"), f"Finding '{f.get('title')}' has empty description"


def test_smoke_python_ends_with_summary(python_code):
    """Pipeline must end with a summary event."""
    call_count = 0

    async def mock_create(**kwargs):
        nonlocal call_count
        call_count += 1
        return _mock_response("[]")

    mock_client = AsyncMock()
    mock_client.messages.create = mock_create

    with patch("app.agents.ai_service.get_client", return_value=mock_client):
        response = client.post("/api/review", json={"code": python_code, "language": "python"})

    events = _parse_sse(response.text)
    assert events[-1]["type"] == "summary"
    assert "score" in events[-1]
