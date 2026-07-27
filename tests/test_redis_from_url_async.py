"""Unit tests for aethon.redis.redis_from_url_async.

Mirrors test_redis_from_url.py for the async factory path.
"""

import logging
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from aethon.redis import redis_from_url_async


# ---------------------------------------------------------------------------
# Empty URL -> None + warning
# ---------------------------------------------------------------------------


def test_empty_url_returns_none(caplog):
    with caplog.at_level(logging.WARNING, logger="aethon.redis.client"):
        result = redis_from_url_async("")
    assert result is None
    assert "url is empty" in caplog.text


# ---------------------------------------------------------------------------
# Plain redis:// -> delegated to redis.asyncio.from_url
# ---------------------------------------------------------------------------


def test_plain_redis_url():
    fake_client = AsyncMock()
    with patch("aethon.redis.client.redis.asyncio.from_url", return_value=fake_client) as mock:
        result = redis_from_url_async("redis://localhost:6379/0")
    mock.assert_called_once_with(
        "redis://localhost:6379/0", decode_responses=False, socket_timeout=5.0
    )
    assert result is fake_client


def test_plain_redis_url_decode_responses():
    fake_client = AsyncMock()
    with patch("aethon.redis.client.redis.asyncio.from_url", return_value=fake_client) as mock:
        result = redis_from_url_async("redis://localhost:6379/0", decode_responses=True)
    mock.assert_called_once_with(
        "redis://localhost:6379/0", decode_responses=True, socket_timeout=5.0
    )
    assert result is fake_client


# ---------------------------------------------------------------------------
# Sentinel URL -> AsyncSentinel master client
# ---------------------------------------------------------------------------


def test_sentinel_url_returns_master_client():
    """Sentinel URL returns the master_for() result."""
    fake_master = AsyncMock()
    fake_sentinel = MagicMock()
    fake_sentinel.master_for.return_value = fake_master

    with patch("aethon.redis.client.AsyncSentinel", return_value=fake_sentinel):
        result = redis_from_url_async("redis-sentinel://sentinel-host:26379/mymaster")

    assert result is fake_master
    fake_sentinel.master_for.assert_called_once()
    args, kwargs = fake_sentinel.master_for.call_args
    assert args[0] == "mymaster"
    assert kwargs["db"] == 0
    assert kwargs["decode_responses"] is False


def test_sentinel_url_with_db_query_param():
    """?db=N is parsed and forwarded to master_for()."""
    fake_master = AsyncMock()
    fake_sentinel = MagicMock()
    fake_sentinel.master_for.return_value = fake_master

    with patch("aethon.redis.client.AsyncSentinel", return_value=fake_sentinel):
        result = redis_from_url_async("redis-sentinel://sentinel-host:26379/mymaster?db=3")

    assert result is fake_master
    _, kwargs = fake_sentinel.master_for.call_args
    assert kwargs["db"] == 3


def test_sentinel_url_decode_responses():
    """decode_responses is forwarded to master_for()."""
    fake_master = AsyncMock()
    fake_sentinel = MagicMock()
    fake_sentinel.master_for.return_value = fake_master

    with patch("aethon.redis.client.AsyncSentinel", return_value=fake_sentinel):
        result = redis_from_url_async(
            "redis-sentinel://sentinel-host:26379/mymaster", decode_responses=True
        )

    assert result is fake_master
    _, kwargs = fake_sentinel.master_for.call_args
    assert kwargs["decode_responses"] is True


# ---------------------------------------------------------------------------
# Error contract
# ---------------------------------------------------------------------------


def test_malformed_url_raises_valueerror():
    with pytest.raises(ValueError):
        redis_from_url_async("http://localhost")


def test_garbage_url_raises():
    with pytest.raises(Exception):
        redis_from_url_async("not-a-url")


def test_sentinel_bad_db_raises_valueerror():
    """?db=abc -> ValueError from int() conversion."""
    with pytest.raises(ValueError):
        redis_from_url_async("redis-sentinel://host:26379/mymaster?db=abc")


def test_sentinel_bad_port_raises_valueerror():
    """host:badport -> ValueError from urllib.parse."""
    with pytest.raises(ValueError):
        redis_from_url_async("redis-sentinel://host:badport/mymaster")


# ---------------------------------------------------------------------------
# Timeout kwargs for plain redis:// path
# ---------------------------------------------------------------------------


def test_custom_socket_timeout():
    """socket_timeout kwarg is forwarded to redis.asyncio.from_url()."""
    fake_client = AsyncMock()
    with patch("aethon.redis.client.redis.asyncio.from_url", return_value=fake_client) as mock:
        redis_from_url_async("redis://localhost:6379/0", socket_timeout=10.0)
    mock.assert_called_once_with(
        "redis://localhost:6379/0", decode_responses=False, socket_timeout=10.0
    )


def test_socket_connect_timeout_forwarded():
    """socket_connect_timeout is forwarded when not None."""
    fake_client = AsyncMock()
    with patch("aethon.redis.client.redis.asyncio.from_url", return_value=fake_client) as mock:
        redis_from_url_async(
            "redis://localhost:6379/0", socket_timeout=10.0, socket_connect_timeout=1.0
        )
    mock.assert_called_once_with(
        "redis://localhost:6379/0",
        decode_responses=False,
        socket_timeout=10.0,
        socket_connect_timeout=1.0,
    )


def test_socket_connect_timeout_none_omitted():
    """socket_connect_timeout=None is NOT passed to redis.asyncio.from_url()."""
    fake_client = AsyncMock()
    with patch("aethon.redis.client.redis.asyncio.from_url", return_value=fake_client) as mock:
        redis_from_url_async("redis://localhost:6379/0", socket_connect_timeout=None)
    call_kwargs = mock.call_args[1]
    assert "socket_connect_timeout" not in call_kwargs


# ---------------------------------------------------------------------------
# Sentinel timeout kwargs
# ---------------------------------------------------------------------------


def test_sentinel_default_timeout():
    """Sentinel uses socket_timeout default (5.0) for both discovery and master."""
    fake_sentinel = MagicMock()
    fake_sentinel.master_for.return_value = AsyncMock()

    with patch("aethon.redis.client.AsyncSentinel", return_value=fake_sentinel) as mock_cls:
        redis_from_url_async("redis-sentinel://host:26379/mymaster")

    _, kwargs = mock_cls.call_args
    assert kwargs["sentinel_kwargs"]["socket_timeout"] == 5.0
    assert kwargs["socket_timeout"] == 5.0


def test_sentinel_decoupled_timeouts():
    """sentinel_socket_timeout decouples discovery from master timeout."""
    fake_sentinel = MagicMock()
    fake_sentinel.master_for.return_value = AsyncMock()

    with patch("aethon.redis.client.AsyncSentinel", return_value=fake_sentinel) as mock_cls:
        redis_from_url_async(
            "redis-sentinel://host:26379/mymaster",
            socket_timeout=10.0,
            sentinel_socket_timeout=1.0,
        )

    _, kwargs = mock_cls.call_args
    assert kwargs["sentinel_kwargs"]["socket_timeout"] == 1.0
    assert kwargs["socket_timeout"] == 10.0


def test_sentinel_connect_timeout_in_both():
    """socket_connect_timeout appears in sentinel_kwargs and master kwargs."""
    fake_sentinel = MagicMock()
    fake_sentinel.master_for.return_value = AsyncMock()

    with patch("aethon.redis.client.AsyncSentinel", return_value=fake_sentinel) as mock_cls:
        redis_from_url_async(
            "redis-sentinel://host:26379/mymaster",
            socket_timeout=10.0,
            socket_connect_timeout=1.0,
            sentinel_socket_timeout=2.0,
        )

    _, kwargs = mock_cls.call_args
    assert kwargs["sentinel_kwargs"]["socket_connect_timeout"] == 1.0
    assert kwargs["socket_connect_timeout"] == 1.0
    assert kwargs["sentinel_kwargs"]["socket_timeout"] == 2.0
    assert kwargs["socket_timeout"] == 10.0


def test_sentinel_socket_timeout_ignored_for_plain_redis():
    """sentinel_socket_timeout is silently ignored for redis:// URLs."""
    fake_client = AsyncMock()
    with patch("aethon.redis.client.redis.asyncio.from_url", return_value=fake_client) as mock:
        redis_from_url_async(
            "redis://localhost:6379/0",
            sentinel_socket_timeout=1.0,
        )
    call_kwargs = mock.call_args[1]
    assert "sentinel_socket_timeout" not in call_kwargs


# ---------------------------------------------------------------------------
# Scheme fallthrough
# ---------------------------------------------------------------------------


def test_rediss_tls_falls_through():
    """rediss:// passes through to redis.asyncio.from_url()."""
    fake_client = AsyncMock()
    with patch("aethon.redis.client.redis.asyncio.from_url", return_value=fake_client) as mock:
        result = redis_from_url_async("rediss://localhost:6380/0")
    mock.assert_called_once_with(
        "rediss://localhost:6380/0", decode_responses=False, socket_timeout=5.0
    )
    assert result is fake_client


def test_unix_socket_falls_through():
    """unix:// passes through to redis.asyncio.from_url()."""
    fake_client = AsyncMock()
    with patch("aethon.redis.client.redis.asyncio.from_url", return_value=fake_client) as mock:
        result = redis_from_url_async("unix:///var/run/redis.sock?db=0")
    mock.assert_called_once_with(
        "unix:///var/run/redis.sock?db=0", decode_responses=False, socket_timeout=5.0
    )
    assert result is fake_client


# ---------------------------------------------------------------------------
# None input (runtime edge case)
# ---------------------------------------------------------------------------


def test_none_url_returns_none(caplog):
    """None is caught by 'if not url:' — same as sync variant."""
    with caplog.at_level(logging.WARNING, logger="aethon.redis.client"):
        result = redis_from_url_async(None)  # type: ignore[arg-type]
    assert result is None
    assert "url is empty" in caplog.text
