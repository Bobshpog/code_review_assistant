"""Pipeline client that calls run_review() directly (no HTTP)."""

from __future__ import annotations

import json
import logging
import time

from app.models.enums import Language
from app.orchestrator import run_review

from .models import PipelineResult

logger = logging.getLogger(__name__)


class FakeRequest:
    """Minimal stand-in for FastAPI Request — never reports disconnect."""

    async def is_disconnected(self) -> bool:
        return False


async def run_pipeline(code: str, language: Language) -> PipelineResult:
    """Run the full review pipeline and collect structured results."""
    request = FakeRequest()
    findings: list[dict] = []
    report_issues: list[dict] = []
    summary = ""

    start = time.perf_counter()

    async for chunk in run_review(request, code, language):
        raw = chunk.removeprefix("data: ").strip()
        if not raw:
            continue
        try:
            event = json.loads(raw)
        except json.JSONDecodeError:
            continue

        event_type = event.get("type")
        if event_type == "finding":
            findings.append(event["finding"])
        elif event_type == "report":
            report_issues = event.get("issues", [])
        elif event_type == "summary":
            summary = event.get("summary", "")

    elapsed_ms = (time.perf_counter() - start) * 1000

    return PipelineResult(
        findings=findings,
        report_issues=report_issues,
        summary=summary,
        latency_ms=elapsed_ms,
    )
