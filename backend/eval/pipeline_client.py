"""Pipeline client — supports direct calls and HTTP against a running server."""

from __future__ import annotations

import json
import logging
import time

import httpx

from app.models.enums import Language

from .models import PipelineResult

logger = logging.getLogger(__name__)

# Module-level target: "direct" or an HTTP URL like "http://localhost:8000"
_target: str = "direct"


def set_target(target: str) -> None:
    global _target
    _target = target


class FakeRequest:
    """Minimal stand-in for FastAPI Request — never reports disconnect."""

    async def is_disconnected(self) -> bool:
        return False


async def run_pipeline(code: str, language: Language) -> PipelineResult:
    """Run the full review pipeline and collect structured results."""
    if _target == "direct":
        return await _run_direct(code, language)
    return await _run_http(code, language)


async def _run_direct(code: str, language: Language) -> PipelineResult:
    """Call run_review() directly (in-process, no HTTP)."""
    from app.orchestrator import run_review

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


async def _run_http(code: str, language: Language) -> PipelineResult:
    """Call the review API over HTTP (SSE stream)."""
    findings: list[dict] = []
    report_issues: list[dict] = []
    summary = ""

    url = f"{_target}/api/review"
    payload = {"code": code, "language": language.value}

    start = time.perf_counter()

    async with httpx.AsyncClient(timeout=httpx.Timeout(120.0)) as client:
        async with client.stream("POST", url, json=payload) as response:
            response.raise_for_status()
            async for line in response.aiter_lines():
                raw = line.removeprefix("data: ").strip()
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
