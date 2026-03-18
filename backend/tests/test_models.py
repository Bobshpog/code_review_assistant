import pytest
from pydantic import ValidationError
from app.models import (
    Language, Severity, Category, Source,
    Finding, LineRange, ReviewRequest,
    ToolResult, ToolRunResult, ToolError,
    FindingEvent, SummaryEvent, ToolsCompleteEvent,
    ReviewSummary,
)


# ── ReviewRequest validation ──────────────────────────────────

def test_review_request_valid():
    req = ReviewRequest(code="print('hi')", language="python")
    assert req.language == Language.PYTHON

def test_review_request_empty_code():
    with pytest.raises(ValidationError):
        ReviewRequest(code="", language="python")

def test_review_request_code_too_long():
    with pytest.raises(ValidationError):
        ReviewRequest(code="x" * 50_001, language="python")

def test_review_request_invalid_language():
    with pytest.raises(ValidationError):
        ReviewRequest(code="x", language="ruby")

def test_review_request_min_length():
    req = ReviewRequest(code="x", language="typescript")
    assert len(req.code) == 1

def test_review_request_max_boundary():
    req = ReviewRequest(code="x" * 50_000, language="java")
    assert len(req.code) == 50_000


# ── Finding creation ──────────────────────────────────────────

def test_finding_complete():
    f = Finding(
        category="security",
        severity="critical",
        source="semgrep",
        title="SQL injection",
        description="String concatenation in SQL query",
        suggestion="Use parameterized queries",
    )
    assert f.line_range is None
    assert f.fixed_code is None
    assert f.category == Category.SECURITY

def test_finding_with_line_range():
    f = Finding(
        category="style",
        severity="info",
        source="ruff",
        title="Missing type hints",
        description="Function lacks type annotations",
        suggestion="Add type hints",
        line_range=LineRange(start=1, end=1),
    )
    assert f.line_range.start == 1

def test_finding_invalid_line_range():
    with pytest.raises(ValidationError):
        LineRange(start=0, end=1)  # start must be >= 1


# ── ToolRunResult ─────────────────────────────────────────────

def _make_finding(title: str = "test", source: str = "semgrep") -> Finding:
    return Finding(
        category="security", severity="warning", source=source,
        title=title, description="desc", suggestion="fix",
    )

def test_tool_run_result_all_findings():
    r = ToolRunResult(
        results=[
            ToolResult(source="semgrep", findings=[_make_finding("f1")]),
            ToolResult(source="ruff", findings=[_make_finding("f2", "ruff"), _make_finding("f3", "ruff")]),
        ],
        errors=[],
    )
    assert len(r.all_findings) == 3

def test_tool_run_result_empty():
    r = ToolRunResult(results=[], errors=[])
    assert len(r.all_findings) == 0

def test_tool_run_result_with_errors():
    r = ToolRunResult(
        results=[ToolResult(source="semgrep", findings=[_make_finding()])],
        errors=[ToolError(source="ruff", error="timeout")],
    )
    assert len(r.all_findings) == 1
    assert len(r.errors) == 1
    assert r.errors[0].error == "timeout"


# ── SSE events serialize correctly ────────────────────────────

def test_finding_event_json():
    event = FindingEvent(finding=_make_finding())
    data = event.model_dump_json()
    assert '"type":"finding"' in data
    assert '"category":"security"' in data

def test_summary_event_json():
    event = SummaryEvent(summary="Found 3 issues", score=65)
    data = event.model_dump_json()
    assert '"type":"summary"' in data
    assert '"score":65' in data

def test_tools_complete_event():
    event = ToolsCompleteEvent(finding_count=5, error_count=1)
    assert event.type == "tools_complete"

def test_review_summary():
    findings = [_make_finding("f1"), _make_finding("f2")]
    summary = ReviewSummary(summary="2 issues found", score=70, findings=findings)
    assert len(summary.findings) == 2
    assert summary.score == 70
