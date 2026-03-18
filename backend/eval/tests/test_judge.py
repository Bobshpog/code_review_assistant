"""Tests for mock judge logic."""

import pytest

from eval.mock_judge import MockJudge
from eval.models import (
    CodeSnippet,
    ExpectedBehavior,
    JudgeVerdict,
    PipelineResult,
    EvalCase,
)


def _make_case() -> EvalCase:
    return EvalCase(
        id="security/sql_injection",
        category="security",
        description="SQL injection via string concat",
        difficulty="easy",
        snippets={
            "python": CodeSnippet(
                language="python",
                code='query = "SELECT * FROM users WHERE id = " + user_id',
                bug_line_start=1,
            )
        },
        expected={
            "python": ExpectedBehavior(
                must_detect=["sql_injection"],
                expected_category="security",
                expected_severity="critical",
                keywords=["parameterized", "prepared"],
            )
        },
    )


class TestJudgeVerdict:
    def test_verdict_from_dict(self):
        v = JudgeVerdict(
            detected=True,
            correct_category=True,
            correct_severity=True,
            actionable=True,
            concise=True,
            score=0.95,
            reasoning="Bug found",
            matched_finding_index=0,
        )
        assert v.detected is True
        assert v.score == 0.95

    def test_verdict_score_bounds(self):
        with pytest.raises(Exception):
            JudgeVerdict(
                detected=True, correct_category=True, correct_severity=True,
                actionable=True, concise=True, score=1.5, reasoning="x",
            )


class TestMockJudge:
    @pytest.fixture
    def judge(self):
        return MockJudge()

    @pytest.mark.asyncio
    async def test_detected_when_keywords_match(self, judge):
        result = PipelineResult(
            findings=[
                {
                    "category": "security",
                    "severity": "critical",
                    "title": "SQL Injection",
                    "description": "Use parameterized queries instead of string concatenation",
                    "suggestion": "Use prepared statements with parameterized queries",
                }
            ],
            report_issues=[],
        )
        verdict = await judge.evaluate(_make_case(), "python", result)
        assert verdict.detected is True
        assert verdict.correct_category is True
        assert verdict.correct_severity is True
        assert verdict.score > 0.5

    @pytest.mark.asyncio
    async def test_not_detected_when_no_keywords(self, judge):
        result = PipelineResult(
            findings=[
                {
                    "category": "style",
                    "severity": "info",
                    "title": "Poor naming",
                    "description": "Variable names could be improved",
                    "suggestion": "Use descriptive names",
                }
            ],
            report_issues=[],
        )
        verdict = await judge.evaluate(_make_case(), "python", result)
        assert verdict.detected is False
        assert verdict.score < 0.5

    @pytest.mark.asyncio
    async def test_empty_findings(self, judge):
        result = PipelineResult(findings=[], report_issues=[])
        verdict = await judge.evaluate(_make_case(), "python", result)
        assert verdict.detected is False
        # concise is vacuously true (0 findings), so score = 0.10
        assert verdict.score == 0.1
