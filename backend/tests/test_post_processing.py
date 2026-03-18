import pytest
from app.models.enums import Category, Severity, Source
from app.models.findings import Finding, LineRange
from app.post_processing import dedup_findings, score_code, rank_findings, build_summary, post_process


def _f(title="test", severity=Severity.WARNING, category=Category.SECURITY, line_start=None):
    return Finding(
        category=category, severity=severity, source=Source.AI,
        title=title, description="d", suggestion="s",
        line_range=LineRange(start=line_start, end=line_start) if line_start else None,
    )


def test_dedup_same_line_similar_title():
    findings = [
        _f("SQL injection vulnerability", line_start=2),
        _f("SQL Injection Vulnerability", line_start=2),  # near-duplicate
    ]
    result = dedup_findings(findings)
    assert len(result) == 1


def test_dedup_different_lines_kept():
    findings = [
        _f("SQL injection", line_start=2),
        _f("SQL injection", line_start=5),
    ]
    result = dedup_findings(findings)
    assert len(result) == 2


def test_dedup_different_titles_kept():
    findings = [
        _f("SQL injection", line_start=2),
        _f("Missing type hints", line_start=2),
    ]
    result = dedup_findings(findings)
    assert len(result) == 2


def test_score_no_findings():
    assert score_code([]) == 100


def test_score_critical():
    assert score_code([_f(severity=Severity.CRITICAL)]) == 75


def test_score_mixed():
    findings = [
        _f(severity=Severity.CRITICAL),
        _f(severity=Severity.WARNING),
        _f(severity=Severity.INFO),
    ]
    assert score_code(findings) == 100 - 25 - 10 - 3  # 62


def test_score_floor_at_zero():
    findings = [_f(severity=Severity.CRITICAL) for _ in range(10)]
    assert score_code(findings) == 0


def test_rank_critical_first():
    findings = [
        _f(severity=Severity.INFO, category=Category.STYLE),
        _f(severity=Severity.CRITICAL, category=Category.SECURITY),
        _f(severity=Severity.WARNING, category=Category.PERFORMANCE),
    ]
    ranked = rank_findings(findings)
    assert ranked[0].severity == Severity.CRITICAL
    assert ranked[1].severity == Severity.WARNING
    assert ranked[2].severity == Severity.INFO


def test_rank_security_before_style_same_severity():
    findings = [
        _f(severity=Severity.WARNING, category=Category.STYLE),
        _f(severity=Severity.WARNING, category=Category.SECURITY),
    ]
    ranked = rank_findings(findings)
    assert ranked[0].category == Category.SECURITY


def test_summary_zero_findings():
    assert "No issues" in build_summary([], 100)


def test_summary_mixed():
    findings = [
        _f(severity=Severity.CRITICAL),
        _f(severity=Severity.WARNING),
        _f(severity=Severity.INFO),
    ]
    s = build_summary(findings, 62)
    assert "3 issues" in s
    assert "1 critical" in s
    assert "62/100" in s


def test_post_process_full():
    findings = [
        _f("SQL injection", Severity.CRITICAL, Category.SECURITY, 2),
        _f("SQL Injection", Severity.WARNING, Category.SECURITY, 2),  # dup
        _f("Missing types", Severity.INFO, Category.STYLE, 1),
    ]
    result = post_process(findings)
    assert len(result.findings) == 2  # deduped
    assert result.findings[0].severity == Severity.CRITICAL  # ranked
    assert result.score >= 0
    assert "Score:" in result.summary
