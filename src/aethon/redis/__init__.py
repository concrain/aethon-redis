"""aethon-redis — shared Redis client factory.

Exports:
    redis_from_url:       Return a sync Redis client from a URL string; ops and cli hold the state operations and the `aethon-redis` command.
    redis_from_url_async: Return an async Redis client from a URL string.

Both handle ``redis://`` and ``redis-sentinel://`` schemes.
Both return ``None`` when the URL is empty.
"""

from aethon.redis.client import redis_from_url, redis_from_url_async

__all__ = ["redis_from_url", "redis_from_url_async"]
