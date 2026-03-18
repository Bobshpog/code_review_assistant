import logging
from typing import AsyncIterator
from fastapi import Request
from pydantic import BaseModel
from app.models.enums import Language
from app.models.findings import Finding
from app.models.events import (
    ToolsStartEvent, ToolsCompleteEvent, FindingEvent,
    AgentStartEvent, AgentCompleteEvent, SummaryEvent, ErrorEvent,
)
from app.config import config
from app.tools.runner import ToolRunner
from app.tools.treesitter_tool import TreeSitterTool
from app.tools.semgrep_tool import SemgrepTool
from app.tools.ruff_tool import RuffTool
from app.tools.lizard_tool import LizardTool
from app.guards.comment_stripper import strip_comments
from app.format import number_lines, format_findings, build_user_message
from app.agents.ai_service import run_parallel_reviewers, REVIEWER_CONFIGS
from app.agents.extraction import extract_findings
from app.agents.report_aggregator import aggregate_findings
from app.post_processing import post_process

logger = logging.getLogger(__name__)

ALL_TOOLS = [TreeSitterTool(), SemgrepTool(), RuffTool(), LizardTool()]


def sse(event: BaseModel) -> str:
    return f"data: {event.model_dump_json()}\n\n"


async def run_review(
    request: Request,
    code: str,
    language: Language,
) -> AsyncIterator[str]:
    """Yields SSE-formatted strings. Stops if client disconnects."""

    all_findings: list[Finding] = []

    yield sse(ToolsStartEvent())

    # Layer 1: deterministic tools
    tool_runner = ToolRunner(tools=ALL_TOOLS, timeout=config.tool_timeout_seconds)
    tool_run = await tool_runner.run_all(code, language)

    for finding in tool_run.all_findings:
        yield sse(FindingEvent(finding=finding))
    all_findings.extend(tool_run.all_findings)

    yield sse(ToolsCompleteEvent(
        finding_count=len(tool_run.all_findings),
        error_count=len(tool_run.errors),
    ))

    if await request.is_disconnected():
        return

    # Layer 2: 3 parallel Haiku reviewers
    try:
        try:
            stripped_code = strip_comments(code, language)
        except Exception as e:
            logger.warning(f"Comment stripping failed, using original code: {e}")
            stripped_code = code
        numbered_code = number_lines(stripped_code)
        user_message = build_user_message(
            language=language.value,
            numbered_code=numbered_code,
            tool_findings_text=format_findings(tool_run.all_findings),
        )

        for name, _ in REVIEWER_CONFIGS:
            yield sse(AgentStartEvent(agent=name))

        reviewer_results = await run_parallel_reviewers(
            user_message, timeout=config.agent_timeout_seconds
        )

        for name, result in reviewer_results.items():
            agent_findings = extract_findings(result.text, code)
            for finding in agent_findings:
                yield sse(FindingEvent(finding=finding))
            all_findings.extend(agent_findings)
            yield sse(AgentCompleteEvent(
                agent=name,
                finding_count=len(agent_findings),
                error=result.error,
            ))

    except Exception as e:
        logger.error(f"Reviewers failed: {e}", exc_info=True)
        yield sse(ErrorEvent(error="AI analysis failed"))

    if await request.is_disconnected():
        return

    # Post-processing: deterministic dedup + summary
    result = post_process(all_findings)
    yield sse(SummaryEvent(summary=result.summary))

    # Report aggregation: AI groups related findings
    yield sse(AgentStartEvent(agent="report"))
    report = await aggregate_findings(all_findings, timeout=config.agent_timeout_seconds)
    if report.coverage < 1.0:
        logger.warning(f"Report coverage: {report.coverage:.0%} — some findings were missed by AI and auto-added")
    yield sse(report)
    yield sse(AgentCompleteEvent(agent="report", finding_count=len(report.issues)))
