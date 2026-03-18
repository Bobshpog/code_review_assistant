"""CLI entry point: python -m eval"""

from __future__ import annotations

import argparse
import asyncio
import logging
import sys

logger = logging.getLogger(__name__)

from .config import eval_config
from .pipeline_client import set_target
from .report import write_reports
from .runner import EvalRunner


def main() -> None:
    parser = argparse.ArgumentParser(description="Run LLM-as-a-Judge evaluation")
    parser.add_argument(
        "--mode",
        choices=["live", "mock"],
        default=eval_config.mode,
        help="live = real LLM judge, mock = keyword heuristics",
    )
    parser.add_argument("--filter", dest="filter_pattern", help='Case filter, e.g. "security/*"')
    parser.add_argument("--language", help="Single language to test")
    parser.add_argument("--category", help="Single category to test")
    parser.add_argument(
        "--target",
        default="direct",
        help='"direct" (in-process) or HTTP URL like "http://localhost:8000"',
    )
    parser.add_argument("--output-dir", default=eval_config.output_dir)
    parser.add_argument("-v", "--verbose", action="store_true")
    args = parser.parse_args()

    # Configure logging — suppress litellm noise unless verbose
    log_level = logging.DEBUG if args.verbose else logging.INFO
    logging.basicConfig(
        level=log_level,
        format="%(asctime)s %(levelname)-8s %(name)s — %(message)s",
    )
    if not args.verbose:
        logging.getLogger("LiteLLM").setLevel(logging.WARNING)
        logging.getLogger("litellm").setLevel(logging.WARNING)
        logging.getLogger("httpx").setLevel(logging.WARNING)
        # Suppress pipeline extraction fallback warnings during eval
        logging.getLogger("app.agents.extraction").setLevel(logging.ERROR)
        logging.getLogger("app.agents.report_aggregator").setLevel(logging.ERROR)
        logging.getLogger("app.tools").setLevel(logging.ERROR)

    if args.target != "direct":
        set_target(args.target)
        logger.info(f"Targeting HTTP server at {args.target}")

    runner = EvalRunner(mode=args.mode)
    report = asyncio.run(
        runner.run_all(
            filter_pattern=args.filter_pattern,
            categories=[args.category] if args.category else None,
            languages=[args.language] if args.language else None,
        )
    )

    json_path, md_path = write_reports(report, args.output_dir)

    # Print summary to stdout
    s = report.summary
    error_count = report.total_cases - len(report.results)
    print(f"\n{'='*60}")
    print(f"Eval complete: {report.run_id}")
    print(f"Mode: {report.mode} | Cases: {report.total_cases} | Results: {len(report.results)} | Errors: {error_count}")
    print(f"Detection: {s.detection_rate:.0%} | Category: {s.category_accuracy:.0%} | Severity: {s.severity_accuracy:.0%}")
    print(f"Actionability: {s.actionability_rate:.0%} | Conciseness: {s.conciseness_rate:.0%} | Avg: {s.avg_score:.2f}")
    if s.failures:
        detection_failures = [f for f in s.failures if not f.get("reasoning", "").startswith("[ERROR]")]
        error_failures = [f for f in s.failures if f.get("reasoning", "").startswith("[ERROR]")]
        if detection_failures:
            print(f"\nDetection failures ({len(detection_failures)}):")
            for f in detection_failures[:10]:
                print(f"  - {f['test_case_id']}/{f['language']}")
            if len(detection_failures) > 10:
                print(f"  ... and {len(detection_failures) - 10} more")
        if error_failures:
            print(f"\nRuntime errors ({len(error_failures)}):")
            for f in error_failures[:10]:
                print(f"  - {f['test_case_id']}/{f['language']}: {f['reasoning']}")
    print(f"\nReports: {json_path}, {md_path}")
    print(f"{'='*60}\n")

    # Exit non-zero if below threshold
    if s.detection_rate < eval_config.min_detection_rate:
        print(f"FAIL: Detection rate {s.detection_rate:.0%} < {eval_config.min_detection_rate:.0%} threshold")
        sys.exit(1)


if __name__ == "__main__":
    main()
