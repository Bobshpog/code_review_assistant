import asyncio
from unittest.mock import AsyncMock, MagicMock, patch
import pytest
from app.agents.ai_service import run_parallel_reviewers, call_reviewer, REVIEWER_CONFIGS


def _mock_response(text: str):
    mock = MagicMock()
    mock.content = [MagicMock(text=text)]
    return mock


@pytest.mark.asyncio
async def test_parallel_reviewers_all_succeed():
    mock_client = AsyncMock()
    mock_client.messages.create = AsyncMock(return_value=_mock_response('[]'))

    with patch("app.agents.ai_service.get_client", return_value=mock_client):
        results = await run_parallel_reviewers("test message", timeout=5.0)

    assert len(results) == 3
    assert all(r == "[]" for r in results.values())
    assert set(results.keys()) == {"security", "performance", "quality"}


@pytest.mark.asyncio
async def test_parallel_reviewers_one_fails():
    call_count = 0

    async def mock_create(**kwargs):
        nonlocal call_count
        call_count += 1
        if call_count == 2:
            raise RuntimeError("API error")
        return _mock_response('[{"category":"security","severity":"info","title":"t","description":"d","suggestion":"s"}]')

    mock_client = AsyncMock()
    mock_client.messages.create = mock_create

    with patch("app.agents.ai_service.get_client", return_value=mock_client):
        results = await run_parallel_reviewers("test", timeout=5.0)

    assert len(results) == 3
    # One failed → "[]", two succeeded
    empty = [v for v in results.values() if v == "[]"]
    assert len(empty) >= 1


@pytest.mark.asyncio
async def test_parallel_reviewers_timeout():
    async def slow_create(**kwargs):
        await asyncio.sleep(60)
        return _mock_response("[]")

    mock_client = AsyncMock()
    mock_client.messages.create = slow_create

    with patch("app.agents.ai_service.get_client", return_value=mock_client):
        results = await run_parallel_reviewers("test", timeout=0.1)

    assert len(results) == 3
    assert all(r == "[]" for r in results.values())  # all timed out


@pytest.mark.asyncio
async def test_reviewer_configs_has_three():
    assert len(REVIEWER_CONFIGS) == 3
    names = [name for name, _ in REVIEWER_CONFIGS]
    assert names == ["security", "performance", "quality"]
