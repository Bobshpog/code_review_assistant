import pytest
from app.tools.ruff_tool import RuffTool
from app.models.enums import Language, Category

tool = RuffTool()

@pytest.mark.asyncio
async def test_unused_import():
    result = await tool.analyze("import os\nx = 1\n", Language.PYTHON)
    titles = " ".join(f.title for f in result.findings)
    assert "F401" in titles or "unused" in titles.lower()

@pytest.mark.asyncio
async def test_missing_docstring():
    result = await tool.analyze("def foo(x):\n    return x\n", Language.PYTHON)
    # ruff with --select ALL catches missing docstrings (D100, D103, etc.)
    assert len(result.findings) >= 1

@pytest.mark.asyncio
async def test_skips_typescript():
    assert not tool.supports(Language.TYPESCRIPT)

@pytest.mark.asyncio
async def test_skips_java():
    assert not tool.supports(Language.JAVA)
