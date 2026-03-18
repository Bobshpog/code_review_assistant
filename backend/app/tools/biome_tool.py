import asyncio
import json
import logging
from app.config import config
from app.models.enums import Language, Source, Category, Severity
from app.models.findings import Finding, LineRange
from app.models.tools import StaticAnalysisTool, ToolResult

logger = logging.getLogger(__name__)

CATEGORY_MAP = {
    "lint/suspicious": Category.LOGIC,
    "lint/correctness": Category.LOGIC,
    "lint/security": Category.SECURITY,
    "lint/style": Category.STYLE,
    "lint/complexity": Category.PERFORMANCE,
    "lint/a11y": Category.STYLE,
    "lint/nursery": Category.STYLE,
    "lint/performance": Category.PERFORMANCE,
}

SEVERITY_MAP = {
    "error": Severity.CRITICAL,
    "warning": Severity.WARNING,
    "info": Severity.INFO,
}

def _get_category(rule_category: str) -> Category:
    for prefix, cat in CATEGORY_MAP.items():
        if rule_category.startswith(prefix):
            return cat
    return Category.STYLE

class BiomeTool(StaticAnalysisTool):
    name = Source.BIOME
    supported_languages = frozenset({Language.TYPESCRIPT})
    categories = frozenset({Category.SECURITY, Category.STYLE, Category.LOGIC, Category.PERFORMANCE})

    async def analyze(self, code: str, language: Language) -> ToolResult:
        biome_path = config.biome_binary_path
        proc = await asyncio.create_subprocess_exec(
            biome_path, "lint", "--stdin-file-path=snippet.ts", "--reporter=json",
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        stdout, stderr = await proc.communicate(input=code.encode())

        findings = []
        try:
            data = json.loads(stdout)
            for diag in data.get("diagnostics", []):
                category_str = diag.get("category", "lint/style")
                sev = SEVERITY_MAP.get(diag.get("severity", "warning"), Severity.WARNING)

                # Extract line from location
                line_start = 1
                line_end = 1
                if "location" in diag and "span" in diag["location"]:
                    # Biome reports byte offsets; approximate line from code
                    span_start = diag["location"]["span"][0]
                    line_start = code[:span_start].count("\n") + 1
                    span_end = diag["location"]["span"][1]
                    line_end = code[:span_end].count("\n") + 1

                findings.append(Finding(
                    category=_get_category(category_str),
                    severity=sev,
                    source=self.name,
                    title=diag.get("category", "Unknown issue"),
                    description=diag.get("description", "Issue detected by Biome"),
                    line_range=LineRange(start=max(1, line_start), end=max(1, line_end)),
                    suggestion=diag.get("advices", [{}])[0].get("description", "Fix the issue") if diag.get("advices") else "Fix the issue",
                ))
        except (json.JSONDecodeError, KeyError, IndexError) as e:
            logger.warning(f"Failed to parse biome output: {e}")

        return ToolResult(source=self.name, findings=findings, raw_output=stdout.decode() if stdout else None)
