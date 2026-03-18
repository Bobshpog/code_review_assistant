"""Tests for the eval runner with mocked pipeline and judge."""

from unittest.mock import AsyncMock, patch

import pytest

from eval.models import JudgeVerdict, PipelineResult
from eval.runner import EvalRunner, _summarize


class TestSummarize:
    def _make_result(self, *, detected=True, category=True, severity=True, actionable=True, concise=True, score=0.9, case_id="security/sql_injection", language="python"):
        from eval.models import EvalResult
        return EvalResult(
            test_case_id=case_id,
            language=language,
            verdict=JudgeVerdict(
                detected=detected,
                correct_category=category,
                correct_severity=severity,
                actionable=actionable,
                concise=concise,
                score=score,
                reasoning="test",
                matched_finding_index=None,
            ),
            findings=[],
            report_issues=[],
            latency_ms=100.0,
        )

    def test_all_passing(self):
        results = [self._make_result() for _ in range(5)]
        s = _summarize(results)
        assert s.detection_rate == 1.0
        assert s.category_accuracy == 1.0
        assert s.avg_score == 0.9
        assert len(s.failures) == 0

    def test_one_failure(self):
        results = [
            self._make_result(),
            self._make_result(detected=False, score=0.1, case_id="logic/off_by_one"),
        ]
        s = _summarize(results)
        assert s.detection_rate == 0.5
        assert len(s.failures) == 1
        assert s.failures[0]["test_case_id"] == "logic/off_by_one"

    def test_by_category_breakdown(self):
        results = [
            self._make_result(case_id="security/sql_injection"),
            self._make_result(case_id="security/xss", detected=False, score=0.2),
            self._make_result(case_id="logic/off_by_one"),
        ]
        s = _summarize(results)
        assert "security" in s.by_category
        assert s.by_category["security"]["total"] == 2
        assert s.by_category["security"]["detected"] == 1

    def test_by_language_breakdown(self):
        results = [
            self._make_result(language="python"),
            self._make_result(language="typescript"),
            self._make_result(language="python"),
        ]
        s = _summarize(results)
        assert s.by_language["python"]["total"] == 2
        assert s.by_language["typescript"]["total"] == 1

    def test_empty_results(self):
        s = _summarize([])
        assert s.detection_rate == 0.0
        assert s.avg_score == 0.0

    def test_errors_appear_in_failures(self):
        results = [self._make_result()]
        errors = [{"test_case_id": "logic/crash", "language": "python", "error": "timeout", "error_type": "TimeoutError"}]
        s = _summarize(results, errors)
        assert len(s.failures) == 1
        assert "[ERROR]" in s.failures[0]["reasoning"]


class TestRunnerWithMocks:
    @pytest.mark.asyncio
    async def test_mock_mode_runs_end_to_end(self):
        mock_pipeline_result = PipelineResult(
            findings=[
                {
                    "category": "security",
                    "severity": "critical",
                    "title": "SQL Injection",
                    "description": "Use parameterized queries",
                    "suggestion": "Use prepared statements",
                }
            ],
            report_issues=[],
            latency_ms=50.0,
        )

        with patch("eval.runner.run_pipeline", new_callable=AsyncMock, return_value=mock_pipeline_result):
            with patch("eval.runner.load_cases") as mock_load:
                from eval.models import CodeSnippet, ExpectedBehavior, EvalCase

                mock_load.return_value = [
                    EvalCase(
                        id="security/sql_injection",
                        category="security",
                        description="SQL injection test",
                        difficulty="easy",
                        snippets={
                            "python": CodeSnippet(
                                language="python",
                                code='q = "SELECT * FROM u WHERE id=" + uid',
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
                ]

                runner = EvalRunner(mode="mock")
                report = await runner.run_all()

                assert report.total_cases == 1
                assert len(report.results) == 1
                assert report.results[0].verdict.detected is True
