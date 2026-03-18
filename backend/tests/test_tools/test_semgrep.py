import pytest
from app.tools.semgrep_tool import SemgrepTool
from app.models.enums import Language, Category

tool = SemgrepTool()

PYTHON_SQL_INJECTION = '''
import sqlite3
def get_user(user_id):
    query = "SELECT * FROM users WHERE id = " + str(user_id)
    cursor = sqlite3.connect(":memory:").cursor()
    cursor.execute(query)
    return cursor.fetchall()
'''

@pytest.mark.asyncio
async def test_python_sql_injection():
    result = await tool.analyze(PYTHON_SQL_INJECTION, Language.PYTHON)
    security = [f for f in result.findings if f.category == Category.SECURITY]
    assert len(security) >= 1

@pytest.mark.asyncio
async def test_safe_python_no_security():
    result = await tool.analyze("x = 1 + 2\nprint(x)\n", Language.PYTHON)
    security = [f for f in result.findings if f.category == Category.SECURITY]
    assert len(security) == 0

@pytest.mark.asyncio
async def test_supports_all_languages():
    assert tool.supports(Language.PYTHON)
    assert tool.supports(Language.TYPESCRIPT)
    assert tool.supports(Language.JAVA)
