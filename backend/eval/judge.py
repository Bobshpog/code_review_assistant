"""LLM judge that evaluates pipeline output using a stronger model."""

from __future__ import annotations

import json
import logging

import litellm

from .config import eval_config
from .judge_prompts import JUDGE_SYSTEM_PROMPT, JUDGE_USER_TEMPLATE
from .models import (
    EvalCase,
    JudgeVerdict,
    PipelineResult,
)

logger = logging.getLogger(__name__)


class LLMJudge:
    """Uses Sonnet to evaluate Haiku's review output via structured output."""

    async def evaluate(
        self,
        case: EvalCase,
        language: str,
        pipeline_result: PipelineResult,
    ) -> JudgeVerdict:
        expected = case.expected[language]
        snippet = case.snippets[language]

        user_message = JUDGE_USER_TEMPLATE.format(
            language=language,
            code=snippet.code,
            bug_id=", ".join(expected.must_detect),
            description=case.description,
            expected_category=expected.expected_category,
            expected_severity=expected.expected_severity,
            keywords=", ".join(expected.keywords),
            finding_count=len(pipeline_result.findings),
            findings_json=json.dumps(pipeline_result.findings, indent=2),
            report_issue_count=len(pipeline_result.report_issues),
            report_issues_json=json.dumps(pipeline_result.report_issues, indent=2),
        )

        response = await litellm.acompletion(
            model=eval_config.judge_model,
            messages=[
                {"role": "system", "content": JUDGE_SYSTEM_PROMPT},
                {"role": "user", "content": user_message},
            ],
            max_tokens=1024,
            temperature=0.0,
            timeout=eval_config.judge_timeout,
            response_format=JudgeVerdict,
        )

        return JudgeVerdict.model_validate_json(
            response.choices[0].message.content
        )
