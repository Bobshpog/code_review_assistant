"""Generate JSON and Markdown reports from eval results."""

from __future__ import annotations

import json
import logging
from pathlib import Path

from .models import EvalReport

logger = logging.getLogger(__name__)


def write_reports(report: EvalReport, output_dir: str) -> tuple[Path, Path]:
    """Write JSON and Markdown reports. Returns (json_path, md_path)."""
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)

    json_path = out / f"{report.run_id}.json"
    md_path = out / f"{report.run_id}.md"

    # JSON
    json_path.write_text(report.model_dump_json(indent=2))
    logger.info(f"JSON report: {json_path}")

    # Markdown
    md_path.write_text(_render_markdown(report))
    logger.info(f"Markdown report: {md_path}")

    return json_path, md_path


def _render_markdown(report: EvalReport) -> str:
    s = report.summary
    lines = [
        f"# Eval Report: {report.run_id}",
        "",
        f"**Mode:** {report.mode} | **Timestamp:** {report.timestamp} | **Cases:** {report.total_cases}",
        "",
        "## Summary",
        "",
        "| Metric | Score |",
        "|---|---|",
        f"| Detection Rate | {s.detection_rate:.0%} |",
        f"| Category Accuracy | {s.category_accuracy:.0%} |",
        f"| Severity Accuracy | {s.severity_accuracy:.0%} |",
        f"| Actionability | {s.actionability_rate:.0%} |",
        f"| Conciseness | {s.conciseness_rate:.0%} |",
        f"| Average Score | {s.avg_score:.2f} |",
        "",
    ]

    # Separate detection failures from errors
    detection_failures = [f for f in s.failures if not f.get("reasoning", "").startswith("[ERROR]")]
    error_failures = [f for f in s.failures if f.get("reasoning", "").startswith("[ERROR]")]

    # Detection failures
    if detection_failures:
        lines.append(f"## Failures ({len(detection_failures)} bugs NOT detected)")
        lines.append("")
        for i, fail in enumerate(detection_failures, 1):
            lines.append(f"### {i}. {fail['test_case_id']} — {fail['language']}")
            lines.append(f"**Judge:** {fail['reasoning']}")
            lines.append("")
    else:
        lines.append("## Failures")
        lines.append("")
        lines.append("None — all bugs detected!")
        lines.append("")

    # Errors (timeouts, crashes)
    if error_failures:
        lines.append(f"## Errors ({len(error_failures)} cases failed to run)")
        lines.append("")
        for fail in error_failures:
            lines.append(f"- **{fail['test_case_id']}/{fail['language']}**: {fail['reasoning']}")
        lines.append("")

    # By category
    if s.by_category:
        lines.append("## Breakdown by Category")
        lines.append("")
        for cat, data in sorted(s.by_category.items()):
            rate = data.get("detection_rate", 0)
            lines.append(
                f"- **{cat.title()}** ({data['total']} cases): "
                f"Detection {rate:.0%} | Avg score {data['avg_score']:.2f}"
            )
        lines.append("")

    # By language
    if s.by_language:
        lines.append("## Breakdown by Language")
        lines.append("")
        for lang, data in sorted(s.by_language.items()):
            rate = data.get("detection_rate", 0)
            lines.append(
                f"- **{lang.title()}** ({data['total']} cases): "
                f"Detection {rate:.0%} | Avg score {data['avg_score']:.2f}"
            )
        lines.append("")

    # Verbose findings (top 5 by description length)
    verbose = []
    for r in report.results:
        for f in r.findings:
            desc_len = len(f.get("description", ""))
            if desc_len > 500:
                verbose.append((r.test_case_id, r.language.value, desc_len))
    if verbose:
        verbose.sort(key=lambda x: x[2], reverse=True)
        lines.append("## UX Concerns")
        lines.append("")
        lines.append(f"- {len(verbose)} findings had verbose output (>500 chars)")
        for case_id, lang, length in verbose[:5]:
            lines.append(f"  - {case_id}/{lang}: {length} chars")
        lines.append("")

    return "\n".join(lines)
