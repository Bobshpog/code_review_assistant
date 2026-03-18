"""Pydantic models for the eval framework."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

from app.models.enums import Category, Language, Severity


class CodeSnippet(BaseModel):
    language: Language
    code: str
    bug_line_start: int | None = None
    bug_line_end: int | None = None


class ExpectedBehavior(BaseModel):
    must_detect: list[str]
    expected_category: Category
    expected_severity: Severity
    keywords: list[str] = Field(default_factory=list)


class EvalCase(BaseModel):
    id: str
    category: Category
    description: str
    difficulty: Literal["easy", "medium", "hard"]
    snippets: dict[str, CodeSnippet]
    expected: dict[str, ExpectedBehavior]


class JudgeVerdict(BaseModel):
    detected: bool
    correct_category: bool
    correct_severity: bool
    actionable: bool
    concise: bool
    score: float = Field(ge=0.0, le=1.0)
    reasoning: str
    matched_finding_index: int | None = None


class PipelineResult(BaseModel):
    findings: list[dict]
    report_issues: list[dict]
    summary: str = ""
    latency_ms: float = 0.0


class EvalResult(BaseModel):
    test_case_id: str
    language: Language
    verdict: JudgeVerdict
    findings: list[dict]
    report_issues: list[dict]
    latency_ms: float


class EvalSummary(BaseModel):
    detection_rate: float
    category_accuracy: float
    severity_accuracy: float
    actionability_rate: float
    conciseness_rate: float
    avg_score: float
    by_category: dict[str, dict]
    by_language: dict[str, dict]
    failures: list[dict]


class EvalReport(BaseModel):
    run_id: str
    timestamp: str
    mode: Literal["live", "mock"]
    total_cases: int
    results: list[EvalResult]
    summary: EvalSummary
