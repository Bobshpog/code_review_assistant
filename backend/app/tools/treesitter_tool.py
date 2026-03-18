import logging
from tree_sitter_language_pack import get_parser
from app.models.enums import Language, Source, Category, Severity
from app.models.findings import Finding, LineRange
from app.models.tools import StaticAnalysisTool, ToolResult

logger = logging.getLogger(__name__)

class TreeSitterTool(StaticAnalysisTool):
    name = Source.TREESITTER
    supported_languages = frozenset({Language.PYTHON, Language.TYPESCRIPT, Language.JAVA})
    categories = frozenset({Category.SYNTAX})

    async def analyze(self, code: str, language: Language) -> ToolResult:
        parser = get_parser(language.value if language != Language.TYPESCRIPT else "typescript")
        tree = parser.parse(code.encode())
        findings = []
        self._collect_errors(tree.root_node, findings)
        return ToolResult(source=self.name, findings=findings)

    def _collect_errors(self, node, findings: list[Finding]):
        if node.is_error or node.is_missing:
            findings.append(Finding(
                category=Category.SYNTAX,
                severity=Severity.CRITICAL,
                source=self.name,
                title=f"Syntax error: unexpected token",
                description=f"Parser encountered an error at this location. The code may be incomplete or have invalid syntax.",
                line_range=LineRange(start=node.start_point.row + 1, end=node.end_point.row + 1),
                suggestion="Fix the syntax error to allow further analysis.",
            ))
        for child in node.children:
            self._collect_errors(child, findings)
