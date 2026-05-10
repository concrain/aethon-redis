"""aethon-redis — shared Redis client factory.

Exports:
    redis_from_url: Return a Redis client from a URL string.
                    Handles both ``redis://`` and ``redis-sentinel://`` schemes.
                    Returns ``None`` when the URL is empty.
"""

from aethon.redis.client import redis_from_url

__all__ = ["redis_from_url"]
