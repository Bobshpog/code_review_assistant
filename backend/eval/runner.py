"""Eval runner — orchestrates pipeline + judge across all test cases."""

from __future__ import annotations

import asyncio
import json
import logging
import traceback
import uuid
from datetime import datetime, timezone
from pathlib import Path

from tqdm import tqdm

from app.models.enums import Language

from .case_loader import load_cases
from .config import eval_config
from .judge import LLMJudge
from .mock_judge import MockJudge
from .models import (
    EvalCase,
    EvalReport,
    EvalResult,
    EvalSummary,
    JudgeVerdict,
    PipelineResult,
)
from .pipeline_client import run_pipeline

logger = logging.getLogger(__name__)


class EvalRunner:
    def __init__(self, mode: str | None = None):
        self.mode = mode or eval_config.mode
        self.judge = MockJudge() if self.mode == "mock" else LLMJudge()

    async def run_all(
        self,
        *,
        filter_pattern: str | None = None,
        categories: list[str] | None = None,
        languages: list[str] | None = None,
    ) -> EvalReport:
        cases = load_cases(
            categories=categories or eval_config.categories,
            languages=languages or eval_config.languages,
            filter_pattern=filter_pattern,
        )

        if not cases:
            logger.warning("No test cases matched filters")

        # Build work items: (case, language) pairs
        work_items = [
            (case, lang)
            for case in cases
            for lang in case.snippets
        ]
        total = len(work_items)

        run_id = f"eval-{datetime.now(timezone.utc).strftime('%Y-%m-%d-%H%M%S')}-{uuid.uuid4().hex[:6]}"

        # Set up incremental persistence
        output_dir = Path(eval_config.output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        partial_path = output_dir / f"{run_id}.partial.jsonl"

        results: list[EvalResult] = []
        errors: list[dict] = []
        semaphore = asyncio.Semaphore(eval_config.concurrency)

        # Progress bar
        pbar = tqdm(total=total, desc="Eval", unit="case", ncols=100)

        async def run_one(case: EvalCase, language: str) -> None:
            async with semaphore:
                case_label = f"{case.id}/{language}"
                try:
                    result = await self._run_single(case, language)
                    results.append(result)
                    # Persist incrementally
                    with open(partial_path, "a") as f:
                        f.write(result.model_dump_json() + "\n")
                    status = "PASS" if result.verdict.detected else "MISS"
                    pbar.set_postfix_str(f"{case_label} {status}", refresh=False)
                except Exception as e:
                    err_info = {
                        "test_case_id": case.id,
                        "language": language,
                        "error": str(e),
                        "error_type": type(e).__name__,
                    }
                    errors.append(err_info)
                    logger.error(f"FAILED {case_label}: {type(e).__name__}: {e}")
                    # Persist error too
                    with open(partial_path, "a") as f:
                        f.write(json.dumps({"_error": err_info}) + "\n")
                    pbar.set_postfix_str(f"{case_label} ERR", refresh=False)
                finally:
                    pbar.update(1)

        # Launch all tasks concurrently — semaphore controls parallelism
        tasks = [asyncio.create_task(run_one(case, lang)) for case, lang in work_items]
        await asyncio.gather(*tasks)

        pbar.close()

        if errors:
            logger.warning(f"{len(errors)}/{total} cases failed (see errors in report)")

        report = EvalReport(
            run_id=run_id,
            timestamp=datetime.now(timezone.utc).isoformat(),
            mode=self.mode,
            total_cases=total,
            results=results,
            summary=_summarize(results, errors),
        )

        # Clean up partial file now that we have the full report
        if partial_path.exists():
            partial_path.unlink()

        return report

    async def _run_single(self, case: EvalCase, language: str) -> EvalResult:
        snippet = case.snippets[language]

        pipeline_result = await asyncio.wait_for(
            run_pipeline(snippet.code, Language(language)),
            timeout=eval_config.pipeline_timeout,
        )

        verdict = await self.judge.evaluate(case, language, pipeline_result)

        return EvalResult(
            test_case_id=case.id,
            language=Language(language),
            verdict=verdict,
            findings=pipeline_result.findings,
            report_issues=pipeline_result.report_issues,
            latency_ms=pipeline_result.latency_ms,
        )


def _summarize(results: list[EvalResult], errors: list[dict] | None = None) -> EvalSummary:
    """Compute aggregate metrics from eval results."""
    if not results:
        return EvalSummary(
            detection_rate=0.0,
            category_accuracy=0.0,
            severity_accuracy=0.0,
            actionability_rate=0.0,
            conciseness_rate=0.0,
            avg_score=0.0,
            by_category={},
            by_language={},
            failures=[],
        )

    n = len(results)
    detected = sum(1 for r in results if r.verdict.detected)
    correct_cat = sum(1 for r in results if r.verdict.correct_category)
    correct_sev = sum(1 for r in results if r.verdict.correct_severity)
    actionable = sum(1 for r in results if r.verdict.actionable)
    concise_count = sum(1 for r in results if r.verdict.concise)
    total_score = sum(r.verdict.score for r in results)

    # Group by category
    by_category: dict[str, dict] = {}
    for r in results:
        cat = r.test_case_id.split("/")[0] if "/" in r.test_case_id else "unknown"
        if cat not in by_category:
            by_category[cat] = {"total": 0, "detected": 0, "avg_score": 0.0}
        by_category[cat]["total"] += 1
        by_category[cat]["detected"] += int(r.verdict.detected)
        by_category[cat]["avg_score"] += r.verdict.score
    for cat_data in by_category.values():
        if cat_data["total"]:
            cat_data["avg_score"] = round(cat_data["avg_score"] / cat_data["total"], 3)
            cat_data["detection_rate"] = round(cat_data["detected"] / cat_data["total"], 3)

    # Group by language
    by_language: dict[str, dict] = {}
    for r in results:
        lang = r.language.value
        if lang not in by_language:
            by_language[lang] = {"total": 0, "detected": 0, "avg_score": 0.0}
        by_language[lang]["total"] += 1
        by_language[lang]["detected"] += int(r.verdict.detected)
        by_language[lang]["avg_score"] += r.verdict.score
    for lang_data in by_language.values():
        if lang_data["total"]:
            lang_data["avg_score"] = round(lang_data["avg_score"] / lang_data["total"], 3)
            lang_data["detection_rate"] = round(lang_data["detected"] / lang_data["total"], 3)

    # Failures: undetected bugs + errored cases
    failures = [
        {
            "test_case_id": r.test_case_id,
            "language": r.language.value,
            "reasoning": r.verdict.reasoning,
        }
        for r in results
        if not r.verdict.detected
    ]
    if errors:
        for err in errors:
            failures.append({
                "test_case_id": err["test_case_id"],
                "language": err["language"],
                "reasoning": f"[ERROR] {err['error_type']}: {err['error']}",
            })

    return EvalSummary(
        detection_rate=round(detected / n, 3),
        category_accuracy=round(correct_cat / n, 3),
        severity_accuracy=round(correct_sev / n, 3),
        actionability_rate=round(actionable / n, 3),
        conciseness_rate=round(concise_count / n, 3),
        avg_score=round(total_score / n, 3),
        by_category=by_category,
        by_language=by_language,
        failures=failures,
    )
