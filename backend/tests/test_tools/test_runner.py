import asyncio
import pytest
from app.models.enums import Language, Source, Category, Severity
from app.models.findings import Finding
from app.models.tools import StaticAnalysisTool, ToolResult
from app.tools.runner import ToolRunner


def _make_finding(title: str = "test") -> Finding:
    return Finding(
        category=Category.SECURITY, severity=Severity.WARNING, source=Source.SEMGREP,
        title=title, description="desc", suggestion="fix",
    )


class MockTool(StaticAnalysisTool):
    name = Source.SEMGREP
    supported_languages = frozenset({Language.PYTHON})
    categories = frozenset({Category.SECURITY})

    async def analyze(self, code: str, language: Language) -> ToolResult:
        return ToolResult(source=self.name, findings=[_make_finding("mock-finding")])


class MockTool2(StaticAnalysisTool):
    name = Source.RUFF
    supported_languages = frozenset({Language.PYTHON})
    categories = frozenset({Category.STYLE})

    async def analyze(self, code: str, language: Language) -> ToolResult:
        return ToolResult(source=self.name, findings=[_make_finding("mock-2")])


class FailingTool(StaticAnalysisTool):
    name = Source.RUFF
    supported_languages = frozenset({Language.PYTHON})
    categories = frozenset({Category.STYLE})

    async def analyze(self, code: str, language: Language) -> ToolResult:
        raise RuntimeError("Tool crashed")


class SlowTool(StaticAnalysisTool):
    name = Source.LIZARD
    supported_languages = frozenset({Language.PYTHON})
    categories = frozenset({Category.PERFORMANCE})

    async def analyze(self, code: str, language: Language) -> ToolResult:
        await asyncio.sleep(60)
        return ToolResult(source=self.name, findings=[])


class TSOnlyTool(StaticAnalysisTool):
    name = Source.SEMGREP
    supported_languages = frozenset({Language.TYPESCRIPT})
    categories = frozenset({Category.STYLE})

    async def analyze(self, code: str, language: Language) -> ToolResult:
        return ToolResult(source=self.name, findings=[_make_finding("ts-only")])


@pytest.mark.asyncio
async def test_runner_parallel_execution():
    runner = ToolRunner([MockTool(), MockTool2()], timeout=5.0)
    result = await runner.run_all("code", Language.PYTHON)
    assert len(result.results) == 2
    assert len(result.errors) == 0
    assert len(result.all_findings) == 2


@pytest.mark.asyncio
async def test_runner_isolates_crash():
    runner = ToolRunner([MockTool(), FailingTool()], timeout=5.0)
    result = await runner.run_all("code", Language.PYTHON)
    assert len(result.results) == 1
    assert len(result.errors) == 1
    assert "crashed" in result.errors[0].error


@pytest.mark.asyncio
async def test_runner_handles_timeout():
    runner = ToolRunner([MockTool(), SlowTool()], timeout=0.1)
    result = await runner.run_all("code", Language.PYTHON)
    assert len(result.results) == 1
    assert len(result.errors) == 1
    assert "Timed out" in result.errors[0].error


@pytest.mark.asyncio
async def test_runner_filters_by_language():
    runner = ToolRunner([MockTool(), TSOnlyTool()], timeout=5.0)
    result = await runner.run_all("code", Language.TYPESCRIPT)
    assert len(result.results) == 1
    assert result.results[0].source == Source.SEMGREP


@pytest.mark.asyncio
async def test_runner_no_applicable_tools():
    runner = ToolRunner([MockTool()], timeout=5.0)  # Python only
    result = await runner.run_all("code", Language.JAVA)
    assert len(result.results) == 0
    assert len(result.errors) == 0


@pytest.mark.asyncio
async def test_runner_all_fail():
    runner = ToolRunner([FailingTool(), FailingTool()], timeout=5.0)
    result = await runner.run_all("code", Language.PYTHON)
    assert len(result.results) == 0
    assert len(result.errors) == 2
