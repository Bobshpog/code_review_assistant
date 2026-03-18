import pytest
from app.agents.extraction import extract_findings
from app.models.enums import Category, Source

CODE_4_LINES = "line1\nline2\nline3\nline4"


def test_valid_json_array():
    response = '[{"category":"security","severity":"critical","source":"ai","title":"SQL injection","description":"desc","suggestion":"fix","line_start":2,"line_end":2}]'
    findings = extract_findings(response, CODE_4_LINES)
    assert len(findings) == 1
    assert findings[0].category == Category.SECURITY
    assert findings[0].source == Source.AI


def test_json_in_code_fence():
    response = '```json\n[{"category":"security","severity":"warning","source":"ai","title":"XSS","description":"d","suggestion":"s","line_start":1,"line_end":1}]\n```'
    findings = extract_findings(response, CODE_4_LINES)
    assert len(findings) == 1


def test_malformed_json():
    findings = extract_findings("this is not json", CODE_4_LINES)
    assert len(findings) == 0


def test_hallucinated_line_numbers():
    response = '[{"category":"security","severity":"info","source":"ai","title":"Issue","description":"d","suggestion":"s","line_start":99,"line_end":99}]'
    findings = extract_findings(response, CODE_4_LINES)
    assert len(findings) == 1
    assert findings[0].line_range is None  # nullified


def test_missing_fields_dropped():
    response = '[{"category":"security"}]'  # missing required fields
    findings = extract_findings(response, CODE_4_LINES)
    assert len(findings) == 0  # dropped


def test_empty_array():
    findings = extract_findings("[]", CODE_4_LINES)
    assert len(findings) == 0


def test_source_always_ai():
    response = '[{"category":"style","severity":"info","source":"semgrep","title":"T","description":"d","suggestion":"s","line_start":1,"line_end":1}]'
    findings = extract_findings(response, CODE_4_LINES)
    assert len(findings) == 1
    assert findings[0].source == Source.AI  # overridden
