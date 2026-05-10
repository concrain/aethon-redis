"""Redis client factory — handles redis:// and redis-sentinel:// schemes.

redis-sentinel://host:port/master_name[?db=N]  → Sentinel master client
redis://host:port/N                             → delegated to redis.from_url()
empty string                                    → None (WARNING logged)
"""

import logging
import urllib.parse

import redis
from redis import Redis
from redis.sentinel import Sentinel

logger = logging.getLogger(__name__)


def redis_from_url(url: str, decode_responses: bool = False) -> Redis | None:
    """Return a Redis client from *url*, or ``None`` when *url* is empty.

    Scheme support:
    - ``redis://``           — delegated to :func:`redis.from_url`.
    - ``redis-sentinel://``  — constructs a :class:`~redis.sentinel.Sentinel`
                               and returns the master client.

    Args:
        url:              Redis connection URL.
        decode_responses: When ``True`` all responses are decoded to ``str``.

    Returns:
        A :class:`~redis.Redis` client, or ``None`` when *url* is empty.
    """
    if not url:
        logger.warning("redis_from_url: REDIS_URL is empty — Redis client not created")
        return None

    if url.startswith("redis-sentinel://"):
        parsed = urllib.parse.urlparse(url)
        host = parsed.hostname or "localhost"
        port = parsed.port or 26379
        master_name = parsed.path.lstrip("/") or "mymaster"
        db = int(urllib.parse.parse_qs(parsed.query).get("db", ["0"])[0])
        sentinel = Sentinel([(host, port)], socket_timeout=1.0)
        return sentinel.master_for(
            master_name, socket_timeout=1.0, db=db, decode_responses=decode_responses
        )

    return redis.from_url(url, decode_responses=decode_responses)
