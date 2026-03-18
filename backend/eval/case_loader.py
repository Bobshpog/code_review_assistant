"""Load and validate YAML test cases from eval/cases/."""

from __future__ import annotations

import logging
from pathlib import Path

import yaml

from app.models.enums import Language

from .models import CodeSnippet, ExpectedBehavior, EvalCase

logger = logging.getLogger(__name__)

CASES_DIR = Path(__file__).parent / "cases"


def load_case(path: Path) -> EvalCase:
    """Load a single YAML test case file."""
    with open(path) as f:
        raw = yaml.safe_load(f)

    snippets: dict[str, CodeSnippet] = {}
    for lang_str, snippet_data in raw.get("snippets", {}).items():
        snippets[lang_str] = CodeSnippet(
            language=Language(lang_str),
            code=snippet_data["code"],
            bug_line_start=snippet_data.get("bug_line_start"),
            bug_line_end=snippet_data.get("bug_line_end"),
        )

    expected: dict[str, ExpectedBehavior] = {}
    for lang_str, exp_data in raw.get("expected", {}).items():
        expected[lang_str] = ExpectedBehavior(**exp_data)

    return EvalCase(
        id=raw["id"],
        category=raw["category"],
        description=raw["description"],
        difficulty=raw.get("difficulty", "easy"),
        snippets=snippets,
        expected=expected,
    )


def load_cases(
    *,
    categories: list[str] | None = None,
    languages: list[str] | None = None,
    filter_pattern: str | None = None,
) -> list[EvalCase]:
    """Load all YAML test cases, optionally filtered.

    filter_pattern: glob-like match on case id, e.g. "security/*" or "security/sql_injection"
    """
    cases: list[EvalCase] = []

    if not CASES_DIR.exists():
        logger.warning(f"Cases directory not found: {CASES_DIR}")
        return cases

    for yaml_file in sorted(CASES_DIR.rglob("*.yaml")):
        try:
            case = load_case(yaml_file)
        except Exception as e:
            logger.error(f"Failed to load {yaml_file}: {e}")
            continue

        # Apply filter_pattern (matches against case id like "security/sql_injection")
        if filter_pattern:
            import fnmatch

            if not fnmatch.fnmatch(case.id, filter_pattern):
                continue

        if categories and case.category not in categories:
            continue

        # Filter snippets/expected to requested languages
        if languages:
            case.snippets = {k: v for k, v in case.snippets.items() if k in languages}
            case.expected = {k: v for k, v in case.expected.items() if k in languages}
            if not case.snippets:
                continue

        cases.append(case)

    logger.info(f"Loaded {len(cases)} test cases")
    return cases
