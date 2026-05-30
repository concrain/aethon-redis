"""Unit tests for aethon.redis.redis_from_url."""

import logging
from unittest.mock import MagicMock, patch

import pytest

from aethon.redis import redis_from_url


# ---------------------------------------------------------------------------
# Empty URL → None + warning
# ---------------------------------------------------------------------------


def test_empty_url_returns_none(caplog):
    with caplog.at_level(logging.WARNING, logger="aethon.redis.client"):
        result = redis_from_url("")
    assert result is None
    assert "url is empty" in caplog.text


# ---------------------------------------------------------------------------
# Plain redis:// → delegated to redis.from_url
# ---------------------------------------------------------------------------


def test_plain_redis_url():
    fake_client = MagicMock()
    with patch("aethon.redis.client.redis.from_url", return_value=fake_client) as mock_from_url:
        result = redis_from_url("redis://localhost:6379/0")
    mock_from_url.assert_called_once_with(
        "redis://localhost:6379/0", decode_responses=False, socket_timeout=5.0
    )
    assert result is fake_client


def test_plain_redis_url_decode_responses():
    fake_client = MagicMock()
    with patch("aethon.redis.client.redis.from_url", return_value=fake_client) as mock_from_url:
        result = redis_from_url("redis://localhost:6379/0", decode_responses=True)
    mock_from_url.assert_called_once_with(
        "redis://localhost:6379/0", decode_responses=True, socket_timeout=5.0
    )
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


# ---------------------------------------------------------------------------
# Story 10b — Error contract test coverage
# ---------------------------------------------------------------------------


# AC1: Malformed URL input → ValueError (not ConnectionError)
def test_malformed_url_raises_valueerror():
    with pytest.raises(ValueError):
        redis_from_url("http://localhost")


def test_garbage_url_raises():
    with pytest.raises(Exception):
        redis_from_url("not-a-url")


# AC2: Sentinel URL parsing bugs (tested-not-fixed, Gap 87)
def test_sentinel_bad_db_raises_valueerror():
    """?db=abc → ValueError from int() conversion."""
    with pytest.raises(ValueError):
        redis_from_url("redis-sentinel://host:26379/mymaster?db=abc")


def test_sentinel_bad_port_raises_valueerror():
    """host:badport → ValueError from urllib.parse."""
    with pytest.raises(ValueError):
        redis_from_url("redis-sentinel://host:badport/mymaster")


def test_sentinel_slash_in_master_name():
    """/my/master → lstrip('/') produces 'my/master' with slash.

    Current behavior: passes 'my/master' as master_name to sentinel.
    This will fail at sentinel discovery, not at parsing.
    Documented-not-fixed (Gap 76).
    """
    fake_master = MagicMock()
    fake_sentinel = MagicMock()
    fake_sentinel.master_for.return_value = fake_master

    with patch("aethon.redis.client.Sentinel", return_value=fake_sentinel):
        redis_from_url("redis-sentinel://host:26379/my/master")

    fake_sentinel.master_for.assert_called_once_with(
        "my/master", socket_timeout=1.0, db=0, decode_responses=False
    )


# AC3: Sentinel credential discard (Gap 51)
def test_sentinel_credentials_silently_discarded():
    """user:pass@ in sentinel URL is parsed but never forwarded."""
    fake_master = MagicMock()
    fake_sentinel = MagicMock()
    fake_sentinel.master_for.return_value = fake_master

    with patch("aethon.redis.client.Sentinel", return_value=fake_sentinel) as mock_cls:
        redis_from_url("redis-sentinel://user:pass@host:26379/mymaster")

    # Sentinel() receives no auth kwargs — credentials silently discarded
    mock_cls.assert_called_once_with([("host", 26379)], socket_timeout=1.0)
    fake_sentinel.master_for.assert_called_once_with(
        "mymaster", socket_timeout=1.0, db=0, decode_responses=False
    )


# AC4: redss:// (TLS) and unix:// fallthrough (Gaps 60, 78)
def test_rediss_tls_falls_through_to_redis_from_url():
    """redss:// is not filtered — passes through to redis.from_url()."""
    fake_client = MagicMock()
    with patch("aethon.redis.client.redis.from_url", return_value=fake_client) as mock:
        result = redis_from_url("rediss://localhost:6380/0")
    mock.assert_called_once_with(
        "rediss://localhost:6380/0", decode_responses=False, socket_timeout=5.0
    )
    assert result is fake_client


def test_unix_socket_falls_through_to_redis_from_url():
    """unix:// is not filtered — passes through to redis.from_url()."""
    fake_client = MagicMock()
    with patch("aethon.redis.client.redis.from_url", return_value=fake_client) as mock:
        result = redis_from_url("unix:///var/run/redis.sock?db=0")
    mock.assert_called_once_with(
        "unix:///var/run/redis.sock?db=0", decode_responses=False, socket_timeout=5.0
    )
    assert result is fake_client


# ---------------------------------------------------------------------------
# Story 5a — Timeout kwargs for plain redis:// path
# ---------------------------------------------------------------------------


def test_custom_socket_timeout():
    """socket_timeout kwarg is forwarded to redis.from_url()."""
    fake_client = MagicMock()
    with patch("aethon.redis.client.redis.from_url", return_value=fake_client) as mock:
        redis_from_url("redis://localhost:6379/0", socket_timeout=10.0)
    mock.assert_called_once_with(
        "redis://localhost:6379/0", decode_responses=False, socket_timeout=10.0
    )


def test_socket_connect_timeout_forwarded():
    """socket_connect_timeout is forwarded when not None."""
    fake_client = MagicMock()
    with patch("aethon.redis.client.redis.from_url", return_value=fake_client) as mock:
        redis_from_url(
            "redis://localhost:6379/0", socket_timeout=10.0, socket_connect_timeout=1.0
        )
    mock.assert_called_once_with(
        "redis://localhost:6379/0",
        decode_responses=False,
        socket_timeout=10.0,
        socket_connect_timeout=1.0,
    )


def test_socket_connect_timeout_none_omitted():
    """socket_connect_timeout=None is NOT passed to redis.from_url()."""
    fake_client = MagicMock()
    with patch("aethon.redis.client.redis.from_url", return_value=fake_client) as mock:
        redis_from_url("redis://localhost:6379/0", socket_connect_timeout=None)
    call_kwargs = mock.call_args[1]
    assert "socket_connect_timeout" not in call_kwargs


def test_sentinel_ignores_timeout_kwargs():
    """Sentinel path ignores socket_timeout/socket_connect_timeout (pre-5b)."""
    fake_master = MagicMock()
    fake_sentinel = MagicMock()
    fake_sentinel.master_for.return_value = fake_master

    with patch("aethon.redis.client.Sentinel", return_value=fake_sentinel) as mock_cls:
        redis_from_url(
            "redis-sentinel://host:26379/mymaster",
            socket_timeout=10.0,
            socket_connect_timeout=1.0,
        )

    # Sentinel still uses hardcoded 1.0 — new kwargs silently ignored
    mock_cls.assert_called_once_with([("host", 26379)], socket_timeout=1.0)
    fake_sentinel.master_for.assert_called_once_with(
        "mymaster", socket_timeout=1.0, db=0, decode_responses=False
    )


# AC5: None input — url: str signature, None not supported but if not url: catches it
def test_none_url_returns_none(caplog):
    """None is caught by 'if not url:' but is not a supported input.

    Gate 1 decision: keep url: str, document that None is not valid.
    This test verifies the current runtime behavior (returns None).
    """
    with caplog.at_level(logging.WARNING, logger="aethon.redis.client"):
        result = redis_from_url(None)  # type: ignore[arg-type]
    assert result is None
    assert "url is empty" in caplog.text
