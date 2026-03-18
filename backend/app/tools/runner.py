import asyncio
import logging
from app.models.enums import Language, Source
from app.models.tools import StaticAnalysisTool, ToolResult, ToolError, ToolRunResult

logger = logging.getLogger(__name__)

class ToolRunner:
    def __init__(self, tools: list[StaticAnalysisTool], timeout: float = 10.0) -> None:
        self._tools = tools
        self._timeout = timeout

    async def run_all(self, code: str, language: Language) -> ToolRunResult:
        applicable = [t for t in self._tools if t.supports(language)]
        results = await asyncio.gather(
            *[
                asyncio.wait_for(t.analyze(code, language), timeout=self._timeout)
                for t in applicable
            ],
            return_exceptions=True,
        )

        completed: list[ToolResult] = []
        errors: list[ToolError] = []
        for tool, result in zip(applicable, results):
            if isinstance(result, asyncio.TimeoutError):
                errors.append(ToolError(source=tool.name, error=f"Timed out after {self._timeout}s"))
            elif isinstance(result, FileNotFoundError):
                errors.append(ToolError(source=tool.name, error=f"Binary not found: {result}"))
            elif isinstance(result, Exception):
                errors.append(ToolError(source=tool.name, error=str(result)))
            else:
                completed.append(result)

        return ToolRunResult(results=completed, errors=errors)
