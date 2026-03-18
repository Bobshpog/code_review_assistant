import pytest
from app.tools.treesitter_tool import TreeSitterTool
from app.models.enums import Language, Category

tool = TreeSitterTool()

@pytest.mark.asyncio
async def test_valid_python():
    result = await tool.analyze("def foo():\n    return 1\n", Language.PYTHON)
    assert len(result.findings) == 0

@pytest.mark.asyncio
async def test_invalid_python():
    result = await tool.analyze("def foo(", Language.PYTHON)
    assert len(result.findings) >= 1
    assert result.findings[0].category == Category.SYNTAX
    assert result.findings[0].line_range is not None

@pytest.mark.asyncio
async def test_invalid_typescript():
    result = await tool.analyze("function foo( {", Language.TYPESCRIPT)
    assert any(f.category == Category.SYNTAX for f in result.findings)

@pytest.mark.asyncio
async def test_invalid_java():
    result = await tool.analyze("public class {", Language.JAVA)
    assert any(f.category == Category.SYNTAX for f in result.findings)

@pytest.mark.asyncio
async def test_valid_java():
    result = await tool.analyze("public class Foo { public void bar() {} }", Language.JAVA)
    syntax = [f for f in result.findings if f.category == Category.SYNTAX]
    assert len(syntax) == 0

@pytest.mark.asyncio
async def test_supports_all_languages():
    assert tool.supports(Language.PYTHON)
    assert tool.supports(Language.TYPESCRIPT)
    assert tool.supports(Language.JAVA)
