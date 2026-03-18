import asyncio
from unittest.mock import AsyncMock, MagicMock, patch
import pytest
from app.agents.ai_service import run_parallel_reviewers, call_reviewer, REVIEWER_CONFIGS


def _make_litellm_response(text: str):
    mock = MagicMock()
    mock.choices = [MagicMock(message=MagicMock(content=text))]
    return mock


@pytest.mark.asyncio
async def test_parallel_reviewers_all_succeed():
    with patch("litellm.acompletion", new_callable=AsyncMock, return_value=_make_litellm_response('[]')):
        results = await run_parallel_reviewers("test message", timeout=5.0)

    assert len(results) == 3
    assert all(r == "[]" for r in results.values())
    assert set(results.keys()) == {"security", "performance", "quality"}


@pytest.mark.asyncio
async def test_parallel_reviewers_one_fails():
    call_count = 0

    async def mock_acompletion(**kwargs):
        nonlocal call_count
        call_count += 1
        if call_count == 2:
            raise RuntimeError("API error")
        return _make_litellm_response('[{"category":"security","severity":"info","title":"t","description":"d","suggestion":"s"}]')

    with patch("litellm.acompletion", new_callable=AsyncMock, side_effect=mock_acompletion):
        results = await run_parallel_reviewers("test", timeout=5.0)

    assert len(results) == 3
    # One failed -> "[]", two succeeded
    empty = [v for v in results.values() if v == "[]"]
    assert len(empty) >= 1


@pytest.mark.asyncio
async def test_parallel_reviewers_timeout():
    async def slow_acompletion(**kwargs):
        await asyncio.sleep(60)
        return _make_litellm_response("[]")

    with patch("litellm.acompletion", new_callable=AsyncMock, side_effect=slow_acompletion):
        results = await run_parallel_reviewers("test", timeout=0.1)

    assert len(results) == 3
    assert all(r == "[]" for r in results.values())  # all timed out


@pytest.mark.asyncio
async def test_reviewer_configs_has_three():
    assert len(REVIEWER_CONFIGS) == 3
    names = [name for name, _ in REVIEWER_CONFIGS]
    assert names == ["security", "performance", "quality"]
