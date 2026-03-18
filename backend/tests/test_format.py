from app.format import number_lines, format_findings, build_user_message
from app.models.enums import Severity, Category, Source
from app.models.findings import Finding, LineRange


def test_number_lines():
    code = "line1\nline2\nline3"
    result = number_lines(code)
    assert "1| line1" in result
    assert "2| line2" in result
    assert "3| line3" in result


def test_number_lines_padding():
    code = "\n".join(f"line{i}" for i in range(100))
    result = number_lines(code)
    assert "  1| line0" in result
    assert "100| line99" in result


def test_format_findings_empty():
    assert format_findings([]) == "(none)"


def test_format_findings_with_items():
    findings = [Finding(
        category=Category.SECURITY, severity=Severity.CRITICAL, source=Source.SEMGREP,
        title="SQL injection", description="d", suggestion="s",
        line_range=LineRange(start=2, end=2),
    )]
    result = format_findings(findings)
    assert "CRITICAL" in result
    assert "SQL injection" in result
    assert "line 2" in result


def test_build_user_message_no_crash_with_braces():
    """Java code contains curly braces — must not crash."""
    java_code = '1| public class Foo {\n2|     void bar() {}\n3| }'
    result = build_user_message("java", java_code, "(none)")
    assert "public class Foo {" in result
    assert "<user_code" in result
    assert "<tool_findings>" in result


def test_build_user_message_includes_findings():
    result = build_user_message("python", "1| x = 1", "- [CRITICAL] SQL injection")
    assert "SQL injection" in result
    assert "Do NOT repeat" in result
