import asyncio
import json
import logging
import shutil
import sys
from pathlib import Path
from app.models.enums import Language, Source, Category, Severity
from app.models.findings import Finding, LineRange
from app.models.tools import StaticAnalysisTool, ToolResult

logger = logging.getLogger(__name__)

def _find_binary(name: str) -> str:
    """Find binary in venv bin dir first, then PATH."""
    venv_bin = Path(sys.executable).parent / name
    if venv_bin.exists():
        return str(venv_bin)
    found = shutil.which(name)
    if found:
        return found
    return name

# Map ruff rule prefixes to categories
CATEGORY_MAP = {
    "E": Category.STYLE,    # pycodestyle errors
    "W": Category.STYLE,    # pycodestyle warnings
    "F": Category.LOGIC,    # pyflakes
    "S": Category.SECURITY, # bandit
    "N": Category.STYLE,    # pep8-naming
    "D": Category.STYLE,    # pydocstyle
    "ANN": Category.STYLE,  # flake8-annotations
    "PERF": Category.PERFORMANCE,
}

def _get_category(code: str) -> Category:
    for prefix, cat in sorted(CATEGORY_MAP.items(), key=lambda x: -len(x[0])):
        if code.startswith(prefix):
            return cat
    return Category.STYLE

class RuffTool(StaticAnalysisTool):
    name = Source.RUFF
    supported_languages = frozenset({Language.PYTHON})
    categories = frozenset({Category.STYLE, Category.PERFORMANCE, Category.LOGIC, Category.SECURITY})

    async def analyze(self, code: str, language: Language) -> ToolResult:
        proc = await asyncio.create_subprocess_exec(
            _find_binary("ruff"), "check", "--stdin-filename", "snippet.py",
            "--output-format", "json", "--select", "ALL", "-",
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        stdout, stderr = await proc.communicate(input=code.encode())

        findings = []
        try:
            results = json.loads(stdout)
            for item in results:
                code_str = item.get("code", "")
                findings.append(Finding(
                    category=_get_category(code_str),
                    severity=Severity.WARNING if code_str.startswith("S") else Severity.INFO,
                    source=self.name,
                    title=f"{code_str}: {item.get('message', 'Issue detected')}",
                    description=item.get("message", ""),
                    line_range=LineRange(
                        start=item.get("location", {}).get("row", 1),
                        end=item.get("end_location", {}).get("row", 1),
                    ),
                    suggestion=f"Fix {code_str} violation",
                    fixed_code=item.get("fix", {}).get("content", None) if item.get("fix") else None,
                ))
        except (json.JSONDecodeError, KeyError) as e:
            logger.warning(f"Failed to parse ruff output: {e}")

        return ToolResult(source=self.name, findings=findings)
