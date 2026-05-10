"""Unit tests for aethon.redis.redis_from_url."""

import logging
from unittest.mock import MagicMock, patch

from aethon.redis import redis_from_url


# ---------------------------------------------------------------------------
# Empty URL → None + warning
# ---------------------------------------------------------------------------


def test_empty_url_returns_none(caplog):
    with caplog.at_level(logging.WARNING, logger="aethon.redis.client"):
        result = redis_from_url("")
    assert result is None
    assert "REDIS_URL is empty" in caplog.text


# ---------------------------------------------------------------------------
# Plain redis:// → delegated to redis.from_url
# ---------------------------------------------------------------------------


def test_plain_redis_url():
    fake_client = MagicMock()
    with patch("aethon.redis.client.redis.from_url", return_value=fake_client) as mock_from_url:
        result = redis_from_url("redis://localhost:6379/0")
    mock_from_url.assert_called_once_with("redis://localhost:6379/0", decode_responses=False)
    assert result is fake_client


def test_plain_redis_url_decode_responses():
    fake_client = MagicMock()
    with patch("aethon.redis.client.redis.from_url", return_value=fake_client) as mock_from_url:
        result = redis_from_url("redis://localhost:6379/0", decode_responses=True)
    mock_from_url.assert_called_once_with("redis://localhost:6379/0", decode_responses=True)
    assert result is fake_client


# ---------------------------------------------------------------------------
# Sentinel URL → Sentinel master client
# ---------------------------------------------------------------------------


def test_sentinel_url_basic():
    fake_master = MagicMock()
    fake_sentinel = MagicMock()
    fake_sentinel.master_for.return_value = fake_master

    with patch("aethon.redis.client.Sentinel", return_value=fake_sentinel) as mock_sentinel_cls:
        result = redis_from_url("redis-sentinel://sentinel-host:26379/mymaster")

    mock_sentinel_cls.assert_called_once_with([("sentinel-host", 26379)], socket_timeout=1.0)
    fake_sentinel.master_for.assert_called_once_with(
        "mymaster", socket_timeout=1.0, db=0, decode_responses=False
    )
    assert result is fake_master


def test_sentinel_url_with_db_query_param():
    fake_master = MagicMock()
    fake_sentinel = MagicMock()
    fake_sentinel.master_for.return_value = fake_master

    with patch("aethon.redis.client.Sentinel", return_value=fake_sentinel):
        result = redis_from_url("redis-sentinel://sentinel-host:26379/mymaster?db=3")

    fake_sentinel.master_for.assert_called_once_with(
        "mymaster", socket_timeout=1.0, db=3, decode_responses=False
    )
    assert result is fake_master


def test_sentinel_url_decode_responses():
    fake_master = MagicMock()
    fake_sentinel = MagicMock()
    fake_sentinel.master_for.return_value = fake_master

    with patch("aethon.redis.client.Sentinel", return_value=fake_sentinel):
        result = redis_from_url(
            "redis-sentinel://sentinel-host:26379/mymaster", decode_responses=True
        )

    fake_sentinel.master_for.assert_called_once_with(
        "mymaster", socket_timeout=1.0, db=0, decode_responses=True
    )
    assert result is fake_master
