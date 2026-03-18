from abc import ABC, abstractmethod
from pydantic import BaseModel
from .enums import Source, Language, Category
from .findings import Finding, CodeMetrics

class ToolResult(BaseModel):
    source: Source
    findings: list[Finding]
    metrics: CodeMetrics | None = None
    raw_output: str | None = None

class ToolError(BaseModel):
    source: Source
    error: str

class ToolRunResult(BaseModel):
    results: list[ToolResult]
    errors: list[ToolError]

    @property
    def all_findings(self) -> list[Finding]:
        return [f for r in self.results for f in r.findings]

class StaticAnalysisTool(ABC):
    name: Source
    supported_languages: frozenset[Language]
    categories: frozenset[Category]

    @abstractmethod
    async def analyze(self, code: str, language: Language) -> ToolResult: ...

    def supports(self, language: Language) -> bool:
        return language in self.supported_languages
