"""AI-powered finding aggregation for the Report view.

Takes all raw findings and groups semantically related ones,
picking the best suggestion per group with source attribution.
Validates that the AI didn't hallucinate or drop any findings.
"""
import asyncio
import json
import logging
import re
from app.models.findings import Finding
from app.models.events import ReportEvent, ReportIssue
import litellm

logger = logging.getLogger(__name__)

AGGREGATOR_MODEL = "bedrock/us.anthropic.claude-haiku-4-5-20251001-v1:0"

AGGREGATOR_PROMPT = """You are a code review report generator. You receive a flat list of findings from multiple tools and AI reviewers. Many findings are about the same underlying issue.

Your job: group related findings into distinct issues. For each issue, write a single clear suggestion that incorporates the best advice from all sources.

Rules:
- Findings about the SAME root cause should be one group, even if different tools describe it differently or categorize differently
- "SQL injection" from semgrep and "SQL injection via string concatenation" from AI are the SAME issue
- "Missing type annotation" and "Missing docstring" are DIFFERENT issues even if on the same line
- "SELECT *" flagged as both performance and style is ONE issue
- Keep the highest severity from any source in the group
- EVERY finding index must appear in exactly one group. Do not skip any.

Return ONLY a JSON array. Each element:
{
  "title": "Clear, concise issue title",
  "category": "security" | "performance" | "logic" | "style",
  "severity": "critical" | "warning" | "info",
  "line_start": <int or null>,
  "suggestion": "Single, actionable recommendation combining the best advice from all sources in this group",
  "fixed_code": "Corrected code snippet, or null",
  "source_indices": [0, 3, 7]
}

CRITICAL: source_indices must collectively cover ALL indices from 0 to N-1, where N is the total number of findings. Every finding must be assigned to exactly one group."""


def _validate_and_fix_coverage(
    groups: list[dict],
    total_findings: int,
    findings: list[Finding],
) -> tuple[list[dict], float]:
    """Validate that all findings are covered. Fix missing ones.

    Returns (fixed_groups, coverage_ratio).
    """
    # Collect all referenced indices
    covered = set()
    for group in groups:
        indices = group.get("source_indices", [])
        # Remove invalid indices
        valid = [i for i in indices if isinstance(i, int) and 0 <= i < total_findings]
        group["source_indices"] = valid
        covered.update(valid)

    # Find missing findings
    missing = set(range(total_findings)) - covered
    original_coverage = (total_findings - len(missing)) / total_findings if total_findings > 0 else 1.0

    if missing:
        logger.warning(f"Aggregator missed {len(missing)} findings: indices {sorted(missing)}")
        # Create a group for each missing finding
        for idx in sorted(missing):
            f = findings[idx]
            groups.append({
                "title": f.title,
                "category": f.category.value,
                "severity": f.severity.value,
                "line_start": f.line_range.start if f.line_range else None,
                "suggestion": f.suggestion,
                "fixed_code": f.fixed_code,
                "source_indices": [idx],
            })

    # Check for duplicates (same index in multiple groups)
    seen = set()
    for group in groups:
        deduped = []
        for idx in group["source_indices"]:
            if idx not in seen:
                seen.add(idx)
                deduped.append(idx)
        group["source_indices"] = deduped

    return groups, original_coverage


async def aggregate_findings(
    findings: list[Finding],
    timeout: float = 15.0,
) -> ReportEvent:
    """Use AI to group related findings into distinct issues.

    Always returns a ReportEvent — falls back to ungrouped findings if AI fails.
    Validates coverage: every finding must appear in exactly one group.
    """
    if not findings:
        return ReportEvent(issues=[], coverage=1.0)

    # Format findings with indices for the LLM
    lines = []
    for i, f in enumerate(findings):
        line_ref = f"line {f.line_range.start}" if f.line_range else "general"
        lines.append(
            f"[{i}] [{f.source}] [{f.category}] [{f.severity}] {f.title} ({line_ref})\n"
            f"    Description: {f.description}\n"
            f"    Suggestion: {f.suggestion}"
        )
    findings_text = "\n\n".join(lines)

    try:
        response = await asyncio.wait_for(
            litellm.acompletion(
                model=AGGREGATOR_MODEL,
                max_tokens=2048,
                messages=[
                    {"role": "system", "content": AGGREGATOR_PROMPT},
                    {"role": "user", "content": f"Group these {len(findings)} findings (indices 0-{len(findings)-1}):\n\n{findings_text}"},
                ],
            ),
            timeout=timeout,
        )

        text = response.choices[0].message.content

        # Parse JSON
        try:
            groups = json.loads(text)
        except json.JSONDecodeError:
            match = re.search(r"```json?\s*(\[.*?\])\s*```", text, re.DOTALL)
            if match:
                groups = json.loads(match.group(1))
            else:
                logger.warning("Aggregator returned non-JSON, falling back")
                return _fallback_report(findings)

        if not isinstance(groups, list):
            return _fallback_report(findings)

        # Validate and fix coverage
        groups, coverage = _validate_and_fix_coverage(groups, len(findings), findings)

        issues = []
        for g in groups:
            issues.append(ReportIssue(
                title=g.get("title", "Unknown"),
                category=g.get("category", "style"),
                severity=g.get("severity", "info"),
                line_start=g.get("line_start"),
                suggestion=g.get("suggestion", "Review this issue"),
                fixed_code=g.get("fixed_code"),
                source_indices=g.get("source_indices", []),
            ))

        return ReportEvent(issues=issues, coverage=coverage)

    except Exception as e:
        logger.warning(f"Finding aggregation failed: {e}")
        return _fallback_report(findings)


def _fallback_report(findings: list[Finding]) -> ReportEvent:
    """Create a 1:1 report when AI aggregation fails."""
    issues = []
    for i, f in enumerate(findings):
        issues.append(ReportIssue(
            title=f.title,
            category=f.category.value,
            severity=f.severity.value,
            line_start=f.line_range.start if f.line_range else None,
            suggestion=f.suggestion,
            fixed_code=f.fixed_code,
            source_indices=[i],
        ))
    return ReportEvent(issues=issues, coverage=1.0)
