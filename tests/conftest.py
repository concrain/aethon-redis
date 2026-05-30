"""Shared fixtures for aethon-redis tests."""

import threading

import pytest
from fakeredis import TcpFakeServer


@pytest.fixture(scope="session")
def fake_redis_server():
    """Session-scoped TcpFakeServer bound to an auto-assigned port.

    Yields the server instance.  The server runs ``serve_forever()``
    in a daemon thread and is shut down after the test session.
    """
    server = TcpFakeServer(("127.0.0.1", 0))
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield server
    server.shutdown()


@pytest.fixture(scope="session")
def fake_redis_url(fake_redis_server):
    """Redis URL pointing at the session-scoped TcpFakeServer."""
    host, port = fake_redis_server.server_address
    return f"redis://{host}:{port}/0"
