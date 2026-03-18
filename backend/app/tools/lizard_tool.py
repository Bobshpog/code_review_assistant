import logging
import lizard as lizard_lib
from app.models.enums import Language, Source, Category, Severity
from app.models.findings import Finding, LineRange, CodeMetrics
from app.models.tools import StaticAnalysisTool, ToolResult

logger = logging.getLogger(__name__)

EXT_MAP = {
    Language.PYTHON: ".py",
    Language.TYPESCRIPT: ".ts",
    Language.JAVA: ".java",
}

COMPLEXITY_THRESHOLD = 10

class LizardTool(StaticAnalysisTool):
    name = Source.LIZARD
    supported_languages = frozenset({Language.PYTHON, Language.TYPESCRIPT, Language.JAVA})
    categories = frozenset({Category.PERFORMANCE})

    async def analyze(self, code: str, language: Language) -> ToolResult:
        ext = EXT_MAP[language]
        analysis = lizard_lib.analyze_file.analyze_source_code(f"snippet{ext}", code)

        findings = []
        for func in analysis.function_list:
            if func.cyclomatic_complexity > COMPLEXITY_THRESHOLD:
                findings.append(Finding(
                    category=Category.PERFORMANCE,
                    severity=Severity.WARNING if func.cyclomatic_complexity <= 20 else Severity.CRITICAL,
                    source=self.name,
                    title=f"High complexity: {func.name} (CCN={func.cyclomatic_complexity})",
                    description=f"Function '{func.name}' has cyclomatic complexity of {func.cyclomatic_complexity}, exceeding threshold of {COMPLEXITY_THRESHOLD}.",
                    line_range=LineRange(start=func.start_line, end=func.end_line),
                    suggestion="Consider breaking this function into smaller, focused functions.",
                ))

        num_funcs = len(analysis.function_list)
        avg_ccn = sum(f.cyclomatic_complexity for f in analysis.function_list) / num_funcs if num_funcs else 0
        max_ccn = max((f.cyclomatic_complexity for f in analysis.function_list), default=0)

        metrics = CodeMetrics(
            lines_of_code=analysis.nloc,
            num_functions=num_funcs,
            avg_cyclomatic_complexity=round(avg_ccn, 1),
            max_cyclomatic_complexity=float(max_ccn),
        )

        return ToolResult(source=self.name, findings=findings, metrics=metrics)
