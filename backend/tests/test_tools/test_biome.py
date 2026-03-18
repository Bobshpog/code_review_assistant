import shutil
import pytest
from app.tools.biome_tool import BiomeTool
from app.models.enums import Language

tool = BiomeTool()

# Skip all tests if biome binary is not available
pytestmark = pytest.mark.skipif(
    shutil.which("biome") is None and not __import__("pathlib").Path("./bin/biome").exists(),
    reason="biome binary not installed"
)

@pytest.mark.asyncio
async def test_ts_unused_var():
    code = 'const unused = "hello";\nconsole.log("world");\n'
    result = await tool.analyze(code, Language.TYPESCRIPT)
    # Biome should detect unused variable
    assert len(result.findings) >= 1

@pytest.mark.asyncio
async def test_skips_python():
    assert not tool.supports(Language.PYTHON)

@pytest.mark.asyncio
async def test_skips_java():
    assert not tool.supports(Language.JAVA)

@pytest.mark.asyncio
async def test_clean_code():
    code = 'const x: number = 1;\nconsole.log(x);\n'
    result = await tool.analyze(code, Language.TYPESCRIPT)
    # Clean code may still have findings from strict rules, just verify it doesn't crash
    assert result.source == "biome"
