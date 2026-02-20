from unittest.mock import AsyncMock, patch

import pytest

from app.core.redis import cache_delete_pattern, cache_get, cache_set, check_rate_limit


@pytest.fixture(autouse=True)
def _unmock_redis(mock_redis):
    """Override the autouse mock_redis so we can test the real functions."""
    pass


class TestCheckRateLimit:
    @pytest.mark.asyncio
    async def test_rate_limit_allows_under_max(self):
        mock_redis = AsyncMock()
        mock_redis.incr = AsyncMock(return_value=1)
        mock_redis.expire = AsyncMock()

        with patch("app.core.redis.get_redis", return_value=mock_redis):
            result = await check_rate_limit("test:key", max_requests=10)
            assert result is True

    @pytest.mark.asyncio
    async def test_rate_limit_blocks_over_max(self):
        mock_redis = AsyncMock()
        mock_redis.incr = AsyncMock(return_value=11)

        with patch("app.core.redis.get_redis", return_value=mock_redis):
            result = await check_rate_limit("test:key", max_requests=10)
            assert result is False

    @pytest.mark.asyncio
    async def test_rate_limit_sets_expire_on_first_request(self):
        mock_redis = AsyncMock()
        mock_redis.incr = AsyncMock(return_value=1)
        mock_redis.expire = AsyncMock()

        with patch("app.core.redis.get_redis", return_value=mock_redis):
            await check_rate_limit("test:key", max_requests=10, window_seconds=60)
            mock_redis.expire.assert_called_once_with("test:key", 60)

    @pytest.mark.asyncio
    async def test_rate_limit_fails_open_on_error(self):
        mock_redis = AsyncMock()
        mock_redis.incr = AsyncMock(side_effect=Exception("Connection error"))

        with patch("app.core.redis.get_redis", return_value=mock_redis):
            result = await check_rate_limit("test:key", max_requests=10)
            assert result is True  # Fail open


class TestCacheFunctions:
    @pytest.mark.asyncio
    async def test_cache_get_returns_none_on_miss(self):
        mock_redis = AsyncMock()
        mock_redis.get = AsyncMock(return_value=None)

        with patch("app.core.redis.get_redis", return_value=mock_redis):
            result = await cache_get("nonexistent:key")
            assert result is None

    @pytest.mark.asyncio
    async def test_cache_get_returns_data_on_hit(self):
        mock_redis = AsyncMock()
        mock_redis.get = AsyncMock(return_value='{"items": [1, 2, 3]}')

        with patch("app.core.redis.get_redis", return_value=mock_redis):
            result = await cache_get("existing:key")
            assert result == {"items": [1, 2, 3]}

    @pytest.mark.asyncio
    async def test_cache_set_stores_data(self):
        mock_redis = AsyncMock()
        mock_redis.set = AsyncMock()

        with patch("app.core.redis.get_redis", return_value=mock_redis):
            await cache_set("my:key", {"data": "value"}, ttl_seconds=30)
            mock_redis.set.assert_called_once()

    @pytest.mark.asyncio
    async def test_cache_delete_pattern_deletes_keys(self):
        mock_redis = AsyncMock()
        mock_redis.scan = AsyncMock(return_value=(0, ["key1", "key2"]))
        mock_redis.delete = AsyncMock()

        with patch("app.core.redis.get_redis", return_value=mock_redis):
            await cache_delete_pattern("prefix:*")
            mock_redis.delete.assert_called_once_with("key1", "key2")
