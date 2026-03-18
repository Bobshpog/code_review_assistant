"""Deterministic mock judge for CI — no LLM calls."""

from __future__ import annotations

import json
import logging

from .models import JudgeVerdict, PipelineResult, EvalCase

logger = logging.getLogger(__name__)


class MockJudge:
    """Keyword-based heuristic judge for fast, deterministic eval runs."""

    async def evaluate(
        self,
        case: EvalCase,
        language: str,
        pipeline_result: PipelineResult,
    ) -> JudgeVerdict:
        expected = case.expected[language]
        findings_text = json.dumps(pipeline_result.findings).lower()
        report_text = json.dumps(pipeline_result.report_issues).lower()
        all_text = findings_text + " " + report_text

        # Detection: check if any expected keyword appears in findings
        keyword_hits = [kw for kw in expected.keywords if kw.lower() in all_text]
        detected = len(keyword_hits) > 0

        # Category: check if any finding has the expected category
        correct_category = any(
            f.get("category", "").lower() == expected.expected_category.value.lower()
            for f in pipeline_result.findings
        )

        # Severity: check if any finding has severity >= expected
        severity_order = {"critical": 3, "warning": 2, "info": 1}
        expected_level = severity_order.get(expected.expected_severity.value, 0)
        correct_severity = any(
            severity_order.get(f.get("severity", "").lower(), 0) >= expected_level
            for f in pipeline_result.findings
        )

        # Actionable: at least one finding has a non-empty suggestion
        actionable = any(
            len(f.get("suggestion", "")) > 10 for f in pipeline_result.findings
        )

        # Concise: no finding description exceeds 500 chars
        concise = all(
            len(f.get("description", "")) <= 500 for f in pipeline_result.findings
        )

        # Find best matching finding index
        matched_idx = None
        for i, f in enumerate(pipeline_result.findings):
            f_text = json.dumps(f).lower()
            if any(kw.lower() in f_text for kw in expected.keywords):
                matched_idx = i
                break

        # Composite score
        dims = {
            "detected": (detected, 0.40),
            "actionable": (actionable, 0.25),
            "correct_category": (correct_category, 0.15),
            "correct_severity": (correct_severity, 0.10),
            "concise": (concise, 0.10),
        }
        score = sum(w for val, w in dims.values() if val)

        reasoning = (
            f"Keywords matched: {keyword_hits or 'none'}. "
            f"{'Bug detected' if detected else 'Bug NOT detected'}."
        )

        return JudgeVerdict(
            detected=detected,
            correct_category=correct_category,
            correct_severity=correct_severity,
            actionable=actionable,
            concise=concise,
            score=round(score, 2),
            reasoning=reasoning,
            matched_finding_index=matched_idx,
        )
