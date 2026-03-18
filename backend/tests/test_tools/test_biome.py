import json
import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from app.tools.biome_tool import BiomeTool, _get_category
from app.models.enums import Language, Category, Severity, Source


tool = BiomeTool()


# --- supports() ---

def test_supports_typescript():
    assert tool.supports(Language.TYPESCRIPT)

def test_skips_python():
    assert not tool.supports(Language.PYTHON)

def test_skips_java():
    assert not tool.supports(Language.JAVA)


# --- _get_category() ---

@pytest.mark.parametrize("rule,expected", [
    ("lint/suspicious/noDoubleEquals", Category.LOGIC),
    ("lint/correctness/noUnusedVariables", Category.LOGIC),
    ("lint/security/noDangerouslySetInnerHTML", Category.SECURITY),
    ("lint/style/useConst", Category.STYLE),
    ("lint/complexity/noForEach", Category.PERFORMANCE),
    ("lint/a11y/useAltText", Category.STYLE),
    ("lint/nursery/noConsoleLog", Category.STYLE),
    ("lint/performance/noDelete", Category.PERFORMANCE),
    ("unknown/rule", Category.STYLE),  # fallback
])
def test_get_category(rule, expected):
    assert _get_category(rule) == expected


# --- analyze() with mocked subprocess ---

def _make_biome_output(diagnostics: list) -> bytes:
    return json.dumps({"diagnostics": diagnostics}).encode()


def _mock_process(stdout: bytes, returncode: int = 0):
    proc = MagicMock()
    proc.communicate = AsyncMock(return_value=(stdout, b""))
    proc.returncode = returncode
    return proc


@pytest.mark.asyncio
async def test_parses_single_finding():
    code = 'const unused = "hello";\nconsole.log("world");\n'
    diag = {
        "category": "lint/correctness/noUnusedVariables",
        "severity": "error",
        "description": "Variable 'unused' is declared but never used.",
        "location": {"span": [6, 12]},  # byte offsets within line 1
        "advices": [{"description": "Remove the unused variable."}],
    }
    proc = _mock_process(_make_biome_output([diag]))

    with patch("asyncio.create_subprocess_exec", AsyncMock(return_value=proc)):
        result = await tool.analyze(code, Language.TYPESCRIPT)

    assert len(result.findings) == 1
    f = result.findings[0]
    assert f.source == Source.BIOME
    assert f.category == Category.LOGIC
    assert f.severity == Severity.CRITICAL
    assert f.title == "lint/correctness/noUnusedVariables"
    assert "unused" in f.description.lower()
    assert f.line_range.start == 1
    assert f.line_range.end == 1
    assert f.suggestion == "Remove the unused variable."


@pytest.mark.asyncio
async def test_parses_multiple_findings():
    code = 'var x = 1;\nvar y = 2;\n'
    diags = [
        {
            "category": "lint/style/noVar",
            "severity": "warning",
            "description": "Use const or let instead of var.",
            "location": {"span": [0, 3]},
        },
        {
            "category": "lint/style/noVar",
            "severity": "warning",
            "description": "Use const or let instead of var.",
            "location": {"span": [11, 14]},
        },
    ]
    proc = _mock_process(_make_biome_output(diags))

    with patch("asyncio.create_subprocess_exec", AsyncMock(return_value=proc)):
        result = await tool.analyze(code, Language.TYPESCRIPT)

    assert len(result.findings) == 2
    assert result.findings[0].line_range.start == 1
    assert result.findings[1].line_range.start == 2


@pytest.mark.asyncio
async def test_line_range_from_byte_offsets():
    code = 'line1\nline2\nline3\n'
    diag = {
        "category": "lint/style/useConst",
        "severity": "info",
        "description": "Issue on line 3.",
        "location": {"span": [12, 17]},  # "line3"
    }
    proc = _mock_process(_make_biome_output([diag]))

    with patch("asyncio.create_subprocess_exec", AsyncMock(return_value=proc)):
        result = await tool.analyze(code, Language.TYPESCRIPT)

    assert result.findings[0].line_range.start == 3
    assert result.findings[0].line_range.end == 3


@pytest.mark.asyncio
async def test_missing_location_defaults_to_line_1():
    diag = {
        "category": "lint/style/useConst",
        "severity": "warning",
        "description": "Some issue.",
    }
    proc = _mock_process(_make_biome_output([diag]))

    with patch("asyncio.create_subprocess_exec", AsyncMock(return_value=proc)):
        result = await tool.analyze("x = 1\n", Language.TYPESCRIPT)

    assert result.findings[0].line_range.start == 1
    assert result.findings[0].line_range.end == 1


@pytest.mark.asyncio
async def test_missing_advices_uses_fallback_suggestion():
    diag = {
        "category": "lint/suspicious/noDoubleEquals",
        "severity": "warning",
        "description": "Use === instead of ==.",
        "location": {"span": [0, 5]},
    }
    proc = _mock_process(_make_biome_output([diag]))

    with patch("asyncio.create_subprocess_exec", AsyncMock(return_value=proc)):
        result = await tool.analyze("x == 1\n", Language.TYPESCRIPT)

    assert result.findings[0].suggestion == "Fix the issue"


@pytest.mark.asyncio
async def test_empty_diagnostics():
    proc = _mock_process(_make_biome_output([]))

    with patch("asyncio.create_subprocess_exec", AsyncMock(return_value=proc)):
        result = await tool.analyze("const x: number = 1;\n", Language.TYPESCRIPT)

    assert result.findings == []
    assert result.source == Source.BIOME


@pytest.mark.asyncio
async def test_invalid_json_returns_empty_findings():
    proc = _mock_process(b"not valid json")

    with patch("asyncio.create_subprocess_exec", AsyncMock(return_value=proc)):
        result = await tool.analyze("x = 1\n", Language.TYPESCRIPT)

    assert result.findings == []
    assert result.source == Source.BIOME


@pytest.mark.asyncio
async def test_severity_mapping():
    diags = [
        {"category": "lint/style/a", "severity": "error", "description": "A."},
        {"category": "lint/style/b", "severity": "warning", "description": "B."},
        {"category": "lint/style/c", "severity": "info", "description": "C."},
        {"category": "lint/style/d", "severity": "unknown", "description": "D."},
    ]
    proc = _mock_process(_make_biome_output(diags))

    with patch("asyncio.create_subprocess_exec", AsyncMock(return_value=proc)):
        result = await tool.analyze("x\n", Language.TYPESCRIPT)

    assert result.findings[0].severity == Severity.CRITICAL
    assert result.findings[1].severity == Severity.WARNING
    assert result.findings[2].severity == Severity.INFO
    assert result.findings[3].severity == Severity.WARNING  # unknown falls back to WARNING


@pytest.mark.asyncio
async def test_raw_output_preserved():
    output = _make_biome_output([])
    proc = _mock_process(output)

    with patch("asyncio.create_subprocess_exec", AsyncMock(return_value=proc)):
        result = await tool.analyze("x\n", Language.TYPESCRIPT)

    assert result.raw_output == output.decode()
