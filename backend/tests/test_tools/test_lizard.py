import pytest
from app.tools.lizard_tool import LizardTool
from app.models.enums import Language, Category

tool = LizardTool()

COMPLEX_PYTHON = """
def complex_func(x):
    if x > 0:
        if x > 10:
            if x > 20:
                for i in range(x):
                    if i % 2:
                        try:
                            pass
                        except Exception:
                            if True:
                                while True:
                                    break
    if x < 0:
        if x < -10:
            if x < -20:
                pass
    return x
"""

@pytest.mark.asyncio
async def test_high_complexity():
    result = await tool.analyze(COMPLEX_PYTHON, Language.PYTHON)
    assert any(f.category == Category.PERFORMANCE for f in result.findings)
    assert any("complexity" in f.title.lower() for f in result.findings)

@pytest.mark.asyncio
async def test_simple_function_no_finding():
    result = await tool.analyze("def add(a, b):\n    return a + b\n", Language.PYTHON)
    perf = [f for f in result.findings if f.category == Category.PERFORMANCE]
    assert len(perf) == 0

@pytest.mark.asyncio
async def test_returns_metrics():
    result = await tool.analyze("def foo():\n    return 1\n", Language.PYTHON)
    assert result.metrics is not None
    assert result.metrics.num_functions == 1
    assert result.metrics.lines_of_code > 0

@pytest.mark.asyncio
async def test_supports_all_languages():
    assert tool.supports(Language.PYTHON)
    assert tool.supports(Language.TYPESCRIPT)
    assert tool.supports(Language.JAVA)
