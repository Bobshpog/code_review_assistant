import asyncio
import logging
from string import Template
import litellm
from app.config import config
from app.agents.prompts.security import SECURITY_PROMPT
from app.agents.prompts.performance import PERFORMANCE_PROMPT
from app.agents.prompts.quality import QUALITY_PROMPT

logger = logging.getLogger(__name__)

# Suppress litellm's verbose logging
litellm.suppress_debug_info = True

OUTPUT_FORMAT = """<output_format>
Respond with ONLY a JSON array. No markdown, no explanation, no code fences.
Each element must have exactly these fields:
{
  "category": "security" | "performance" | "logic" | "style",
  "severity": "critical" | "warning" | "info",
  "title": "Short title (max 200 chars)",
  "description": "Detailed explanation (max 2000 chars)",
  "line_start": <int from the line numbers shown, or null>,
  "line_end": <int from the line numbers shown, or null>,
  "suggestion": "Actionable fix recommendation (max 2000 chars)",
  "fixed_code": "Corrected code snippet, or null"
}
If no issues found beyond tool findings, return: []
</output_format>"""

SECURITY_SYSTEM = Template(SECURITY_PROMPT).safe_substitute(output_format=OUTPUT_FORMAT)
PERF_SYSTEM = Template(PERFORMANCE_PROMPT).safe_substitute(output_format=OUTPUT_FORMAT)
QUALITY_SYSTEM = Template(QUALITY_PROMPT).safe_substitute(output_format=OUTPUT_FORMAT)

REVIEWER_CONFIGS: list[tuple[str, str]] = [
    ("security", SECURITY_SYSTEM),
    ("performance", PERF_SYSTEM),
    ("quality", QUALITY_SYSTEM),
]

REVIEWER_MODEL = "bedrock/us.anthropic.claude-haiku-4-5-20251001-v1:0"


async def call_reviewer(
    system_prompt: str,
    user_message: str,
    timeout: float = 15.0,
) -> str:
    """Single Haiku call via litellm with timeout."""
    response = await asyncio.wait_for(
        litellm.acompletion(
            model=REVIEWER_MODEL,
            max_tokens=2048,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_message},
            ],
        ),
        timeout=timeout,
    )
    return response.choices[0].message.content


class ReviewerResult:
    """Result from a single reviewer — either response text or error."""
    def __init__(self, text: str = "[]", error: str | None = None):
        self.text = text
        self.error = error


async def run_parallel_reviewers(
    user_message: str,
    timeout: float = 15.0,
) -> dict[str, ReviewerResult]:
    """Run 3 reviewer agents in parallel. Returns per-reviewer results with error info."""
    tasks = {
        name: asyncio.create_task(call_reviewer(prompt, user_message, timeout))
        for name, prompt in REVIEWER_CONFIGS
    }

    results: dict[str, ReviewerResult] = {}
    for name, task in tasks.items():
        try:
            text = await task
            results[name] = ReviewerResult(text=text)
        except asyncio.TimeoutError:
            logger.warning(f"Reviewer {name} timed out after {timeout}s")
            results[name] = ReviewerResult(error=f"Timed out after {timeout}s")
        except Exception as e:
            logger.warning(f"Reviewer {name} failed: {e}")
            results[name] = ReviewerResult(error=str(e))
    return results
