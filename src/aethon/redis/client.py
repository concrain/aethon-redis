"""Redis client factory — handles redis:// and redis-sentinel:// schemes.

redis-sentinel://host:port/master_name[?db=N]  → Sentinel master client
redis://host:port/N                             → delegated to redis.from_url()
empty string                                    → None (WARNING logged)
"""

import logging
import urllib.parse

import redis
import redis.asyncio
from redis import Redis
from redis.asyncio import Redis as AsyncRedis
from redis.asyncio.sentinel import Sentinel as AsyncSentinel
from redis.sentinel import Sentinel

logger = logging.getLogger(__name__)


def _build_sentinel_client(
    host: str,
    port: int,
    master_name: str,
    db: int,
    decode_responses: bool,
    socket_timeout: float,
    socket_connect_timeout: float | None,
    sentinel_socket_timeout: float | None,
) -> Redis:
    """Construct a Sentinel master client with decoupled timeouts."""
    sentinel_to = sentinel_socket_timeout if sentinel_socket_timeout is not None else socket_timeout

    sentinel_kw: dict = {"socket_timeout": sentinel_to}
    if socket_connect_timeout is not None:
        sentinel_kw["socket_connect_timeout"] = socket_connect_timeout

    master_kw: dict = {"socket_timeout": socket_timeout}
    if socket_connect_timeout is not None:
        master_kw["socket_connect_timeout"] = socket_connect_timeout

    sentinel = Sentinel(
        [(host, port)],
        sentinel_kwargs=sentinel_kw,
        **master_kw,
    )
    return sentinel.master_for(master_name, db=db, decode_responses=decode_responses)


def redis_from_url(
    url: str,
    decode_responses: bool = False,
    socket_timeout: float = 5.0,
    socket_connect_timeout: float | None = None,
    sentinel_socket_timeout: float | None = None,
) -> Redis | None:
    """Return a Redis client from *url*, or ``None`` when *url* is empty.

    **Error contract:**

    - **Returns ``None``** when *url* is empty (``""``).  This means
      "Redis is intentionally disabled" — callers must handle gracefully.
    - **Raises** for any non-empty URL that is malformed, unreachable, or
      fails authentication.  Any non-empty URL either returns a
      :class:`~redis.Redis` instance or raises — never ``None``.
    - The sentinel path (``redis-sentinel://``) raises :class:`ValueError`
      from this package's own URL parsing for invalid ``db`` query params
      (e.g. ``?db=abc``) and malformed ``host:port`` values — not from
      redis-py.

    **Supported schemes:**

    - ``redis://``           — delegated to :func:`redis.from_url`.
    - ``rediss://``          — TLS, delegated to :func:`redis.from_url`.
    - ``unix://``            — Unix socket, delegated to :func:`redis.from_url`.
    - ``redis-sentinel://``  — constructs a :class:`~redis.sentinel.Sentinel`
                               and returns the master client.
    - Any other scheme supported by :func:`redis.from_url` passes through.

    **Connection lifecycle:** The returned client owns a connection pool
    (``auto_close_connection_pool=True``).  For scoped usage, use as a
    context manager (``with redis_from_url(...) as client:``).  For
    long-lived singletons, call ``client.close()`` at shutdown.

    **Timeout behavior:**

    - ``socket_timeout`` defaults to ``5.0`` s.  Without a timeout,
      redis-py blocks forever on server failure — the factory enforces
      a safe default.  Callers needing blocking sockets must use
      :func:`redis.from_url` directly.
    - Sync timeouts above ``2.0`` s risk freezing an async event loop.
    - When ``socket_connect_timeout`` is ``None``, redis-py falls back
      to ``socket_timeout`` for connection establishment.  The manager
      use case (10 s command, 1 s connect) requires both params.
    - ``sentinel_socket_timeout`` controls sentinel discovery timeout
      independently from master command timeout.  When ``None``, falls
      back to ``socket_timeout``.  Silently ignored for non-sentinel URLs.

    Args:
        url:                    Redis connection URL.  Must be ``str``.
                                Passing ``None`` is not supported.
        decode_responses:       When ``True`` all responses are decoded
                                to ``str``.
        socket_timeout:         Command timeout in seconds.
        socket_connect_timeout: Connection establishment timeout.
                                ``None`` falls back to *socket_timeout*.
        sentinel_socket_timeout: Sentinel discovery timeout.  ``None``
                                falls back to *socket_timeout*.  Ignored
                                for non-sentinel URLs.

    Returns:
        A :class:`~redis.Redis` client, or ``None`` when *url* is empty.

    Raises:
        ValueError: Malformed URL (bad scheme, invalid port, non-integer db).
        redis.exceptions.ConnectionError: Valid URL but server unreachable.
        redis.sentinel.MasterNotFoundError: Sentinel reachable but master
            not found.
    """
    if not url:
        logger.warning("redis_from_url: url is empty — Redis client not created")
        return None

    if url.startswith("redis-sentinel://"):
        parsed = urllib.parse.urlparse(url)
        host = parsed.hostname or "localhost"
        port = parsed.port or 26379
        master_name = parsed.path.lstrip("/") or "mymaster"
        db = int(urllib.parse.parse_qs(parsed.query).get("db", ["0"])[0])
        return _build_sentinel_client(
            host, port, master_name, db, decode_responses,
            socket_timeout, socket_connect_timeout, sentinel_socket_timeout,
        )

    timeout_kwargs: dict = {"socket_timeout": socket_timeout}
    if socket_connect_timeout is not None:
        timeout_kwargs["socket_connect_timeout"] = socket_connect_timeout

    return redis.from_url(url, decode_responses=decode_responses, **timeout_kwargs)


def _build_sentinel_client_async(
    host: str,
    port: int,
    master_name: str,
    db: int,
    decode_responses: bool,
    socket_timeout: float,
    socket_connect_timeout: float | None,
    sentinel_socket_timeout: float | None,
) -> AsyncRedis:
    """Construct an async Sentinel master client with decoupled timeouts."""
    sentinel_to = sentinel_socket_timeout if sentinel_socket_timeout is not None else socket_timeout

    sentinel_kw: dict = {"socket_timeout": sentinel_to}
    if socket_connect_timeout is not None:
        sentinel_kw["socket_connect_timeout"] = socket_connect_timeout

    master_kw: dict = {"socket_timeout": socket_timeout}
    if socket_connect_timeout is not None:
        master_kw["socket_connect_timeout"] = socket_connect_timeout

    sentinel = AsyncSentinel(
        [(host, port)],
        sentinel_kwargs=sentinel_kw,
        **master_kw,
    )
    return sentinel.master_for(master_name, db=db, decode_responses=decode_responses)


def redis_from_url_async(
    url: str,
    decode_responses: bool = False,
    socket_timeout: float = 5.0,
    socket_connect_timeout: float | None = None,
    sentinel_socket_timeout: float | None = None,
) -> AsyncRedis | None:
    """Return an async Redis client from *url*, or ``None`` when *url* is empty.

    Async mirror of :func:`redis_from_url`.  Same URL parsing, same error
    contract, same timeout defaults — but returns
    :class:`redis.asyncio.Redis` instead of :class:`redis.Redis`.

    See :func:`redis_from_url` for full parameter documentation.
    """
    if not url:
        logger.warning("redis_from_url_async: url is empty — Redis client not created")
        return None

    if url.startswith("redis-sentinel://"):
        parsed = urllib.parse.urlparse(url)
        host = parsed.hostname or "localhost"
        port = parsed.port or 26379
        master_name = parsed.path.lstrip("/") or "mymaster"
        db = int(urllib.parse.parse_qs(parsed.query).get("db", ["0"])[0])
        return _build_sentinel_client_async(
            host, port, master_name, db, decode_responses,
            socket_timeout, socket_connect_timeout, sentinel_socket_timeout,
        )

    timeout_kwargs: dict = {"socket_timeout": socket_timeout}
    if socket_connect_timeout is not None:
        timeout_kwargs["socket_connect_timeout"] = socket_connect_timeout

    return redis.asyncio.from_url(url, decode_responses=decode_responses, **timeout_kwargs)
