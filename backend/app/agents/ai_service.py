import asyncio
import logging
from string import Template
from anthropic import AnthropicBedrock, AsyncAnthropicBedrock
from app.config import config
from app.agents.prompts.security import SECURITY_PROMPT
from app.agents.prompts.performance import PERFORMANCE_PROMPT
from app.agents.prompts.quality import QUALITY_PROMPT

logger = logging.getLogger(__name__)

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

REVIEWER_MODEL = "anthropic.claude-haiku-4-5-20251001-v1:0"


def get_client() -> AsyncAnthropicBedrock:
    return AsyncAnthropicBedrock(api_key=config.bedrock_api_key.get_secret_value())


async def call_reviewer(
    client: AsyncAnthropicBedrock,
    system_prompt: str,
    user_message: str,
    timeout: float = 15.0,
) -> str:
    """Single Haiku call with timeout."""
    response = await asyncio.wait_for(
        client.messages.create(
            model=REVIEWER_MODEL,
            max_tokens=2048,
            system=[{
                "type": "text",
                "text": system_prompt,
                "cache_control": {"type": "ephemeral"},
            }],
            messages=[{"role": "user", "content": user_message}],
        ),
        timeout=timeout,
    )
    return response.content[0].text


async def run_parallel_reviewers(
    user_message: str,
    timeout: float = 15.0,
) -> dict[str, str]:
    """Run 3 reviewer agents in parallel."""
    client = get_client()
    tasks = {
        name: asyncio.create_task(call_reviewer(client, prompt, user_message, timeout))
        for name, prompt in REVIEWER_CONFIGS
    }

    results: dict[str, str] = {}
    for name, task in tasks.items():
        try:
            results[name] = await task
        except (asyncio.TimeoutError, Exception) as e:
            logger.warning(f"Reviewer {name} failed: {e}")
            results[name] = "[]"
    return results
