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

JAVA_SQL_INJECTION = '''
import java.sql.*;
public class UserDAO {
    public void getUser(String username) throws SQLException {
        Connection conn = DriverManager.getConnection("jdbc:mysql://localhost/db");
        Statement stmt = conn.createStatement();
        String query = "SELECT * FROM users WHERE username = '" + username + "'";
        ResultSet rs = stmt.executeQuery(query);
    }
}
'''

TS_INNERHTML_XSS = '''
function render(input: string) {
    document.getElementById("output")!.innerHTML = input;
}
'''


@pytest.mark.asyncio
async def test_java_sql_injection():
    result = await tool.analyze(JAVA_SQL_INJECTION, Language.JAVA)
    security = [f for f in result.findings if f.category == Category.SECURITY]
    assert len(security) >= 1


@pytest.mark.asyncio
async def test_typescript_xss():
    result = await tool.analyze(TS_INNERHTML_XSS, Language.TYPESCRIPT)
    security = [f for f in result.findings if f.category == Category.SECURITY]
    assert len(security) >= 1


@pytest.mark.asyncio
async def test_supports_all_languages():
    assert tool.supports(Language.PYTHON)
    assert tool.supports(Language.TYPESCRIPT)
    assert tool.supports(Language.JAVA)
