"""Integration tests for aethon.redis — real TCP via TcpFakeServer.

These tests exercise redis_from_url end-to-end without mocking.
Unit tests live in test_redis_from_url.py (Story 10b).
"""

import threading

import pytest
import redis as redis_lib
from fakeredis import TcpFakeServer

from aethon.redis import redis_from_url


# ---------------------------------------------------------------------------
# AC3(a): Construction — redis_from_url returns a usable client
# ---------------------------------------------------------------------------


def test_construction_returns_redis_client(fake_redis_url):
    """redis_from_url returns a Redis instance (redis-py connects lazily)."""
    client = redis_from_url(fake_redis_url)
    assert isinstance(client, redis_lib.Redis)
    client.close()


# ---------------------------------------------------------------------------
# AC3(b): Operation — set/get round trip
# ---------------------------------------------------------------------------


def test_set_get_round_trip(fake_redis_url):
    """Set and get a key through the factory-created client."""
    client = redis_from_url(fake_redis_url)
    client.set("integration:key", "value")
    assert client.get("integration:key") == b"value"
    client.close()


def test_decode_responses_round_trip(fake_redis_url):
    """decode_responses=True returns str, not bytes."""
    client = redis_from_url(fake_redis_url, decode_responses=True)
    client.set("integration:decode", "hello")
    result = client.get("integration:decode")
    assert result == "hello"
    assert isinstance(result, str)
    client.close()


def test_custom_timeout_round_trip(fake_redis_url):
    """Custom socket_timeout works for normal operations."""
    client = redis_from_url(fake_redis_url, socket_timeout=2.0)
    client.set("integration:timeout", "ok")
    assert client.get("integration:timeout") == b"ok"
    client.close()


# ---------------------------------------------------------------------------
# AC3(c): Failure — server goes away
# ---------------------------------------------------------------------------


@pytest.mark.timeout(5)
def test_server_shutdown_raises_connection_error():
    """After server shutdown, client raises ConnectionError (not hang).

    Uses a dedicated TcpFakeServer so we don't break the session fixture.
    The factory's safe default timeout (5.0s) prevents infinite blocking.
    """
    server = TcpFakeServer(("127.0.0.1", 0))
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()

    host, port = server.server_address
    url = f"redis://{host}:{port}/0"
    client = redis_from_url(url, socket_timeout=1.0)

    # Verify it works first
    client.set("alive", "yes")
    assert client.get("alive") == b"yes"

    # Kill server, clear cached connections
    server.shutdown()
    client.connection_pool.disconnect()

    with pytest.raises((redis_lib.ConnectionError, redis_lib.TimeoutError)):
        client.get("alive")

    client.close()


# ---------------------------------------------------------------------------
# AC4: Malformed URL — integration (no mocking)
# ---------------------------------------------------------------------------


def test_empty_url_returns_none_integration():
    """Empty URL returns None without contacting any server."""
    assert redis_from_url("") is None
