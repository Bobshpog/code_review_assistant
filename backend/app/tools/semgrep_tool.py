import asyncio
import json
import logging
import shutil
import sys
from pathlib import Path
from app.models.enums import Language, Source, Category, Severity
from app.models.findings import Finding, LineRange
from app.models.tools import StaticAnalysisTool, ToolResult
from app.tools.tempfile_util import write_temp_file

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

SEVERITY_MAP = {
    "ERROR": Severity.CRITICAL,
    "WARNING": Severity.WARNING,
    "INFO": Severity.INFO,
}

class SemgrepTool(StaticAnalysisTool):
    name = Source.SEMGREP
    supported_languages = frozenset({Language.PYTHON, Language.TYPESCRIPT, Language.JAVA})
    categories = frozenset({Category.SECURITY})

    async def analyze(self, code: str, language: Language) -> ToolResult:
        async with write_temp_file(code, language) as path:
            proc = await asyncio.create_subprocess_exec(
                _find_binary("semgrep"), "scan", "--json", "--config=auto",
                "--max-memory", "512", "--jobs", "1", "--timeout", "5",
                "--quiet", str(path),
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            stdout, stderr = await proc.communicate()

        findings = []
        try:
            data = json.loads(stdout)
            for result in data.get("results", []):
                sev = SEVERITY_MAP.get(result.get("extra", {}).get("severity", "WARNING"), Severity.WARNING)
                findings.append(Finding(
                    category=Category.SECURITY,
                    severity=sev,
                    source=self.name,
                    title=result.get("check_id", "Unknown rule").split(".")[-1].replace("-", " ").title(),
                    description=result.get("extra", {}).get("message", "Security issue detected"),
                    line_range=LineRange(
                        start=result.get("start", {}).get("line", 1),
                        end=result.get("end", {}).get("line", 1),
                    ),
                    suggestion=result.get("extra", {}).get("fix", "Review and fix the security issue"),
                    fixed_code=result.get("extra", {}).get("fix", None),
                ))
        except (json.JSONDecodeError, KeyError) as e:
            logger.warning(f"Failed to parse semgrep output: {e}")

        return ToolResult(source=self.name, findings=findings, raw_output=stdout.decode() if stdout else None)
