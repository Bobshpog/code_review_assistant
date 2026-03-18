import json
import re
import logging
from pydantic import ValidationError
from app.models.enums import Source
from app.models.findings import Finding

logger = logging.getLogger(__name__)


def extract_findings(llm_response: str, code: str) -> list[Finding]:
    """Parse reviewer output into validated Finding objects.
    Validates line numbers against actual code to catch LLM hallucinations.
    """
    total_lines = code.count("\n") + 1

    try:
        raw = json.loads(llm_response)
    except json.JSONDecodeError:
        logger.warning("Agent returned non-JSON, attempting code fence extraction")
        match = re.search(r"```json?\s*(\[.*?\])\s*```", llm_response, re.DOTALL)
        if not match:
            return []
        try:
            raw = json.loads(match.group(1))
        except json.JSONDecodeError:
            return []

    if not isinstance(raw, list):
        return []

    findings: list[Finding] = []
    for item in raw:
        if not isinstance(item, dict):
            continue
        try:
            item["source"] = Source.AI

            # Validate line numbers
            line_start = item.get("line_start")
            line_end = item.get("line_end")
            if line_start is not None and (line_start < 1 or line_start > total_lines):
                logger.warning(f"Hallucinated line_start={line_start} (code has {total_lines} lines)")
                item["line_start"] = None
                item["line_end"] = None
                item["line_range"] = None
            elif line_end is not None and line_end > total_lines:
                item["line_end"] = total_lines

            # Convert flat line_start/line_end to line_range if needed
            if "line_range" not in item and item.get("line_start"):
                item["line_range"] = {
                    "start": item.pop("line_start"),
                    "end": item.pop("line_end") or item["line_range"]["start"],
                }
            else:
                item.pop("line_start", None)
                item.pop("line_end", None)

            findings.append(Finding.model_validate(item))
        except (ValidationError, KeyError, TypeError) as e:
            logger.warning(f"Dropping malformed finding: {e}")
    return findings
