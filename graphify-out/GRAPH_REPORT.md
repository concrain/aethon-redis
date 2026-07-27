# Graph Report - redis  (2026-07-26)

## Corpus Check
- 11 files · ~8,474 words
- Verdict: corpus is large enough that graph structure adds value.

## Summary
- 181 nodes · 281 edges · 12 communities (11 shown, 1 thin omitted)
- Extraction: 83% EXTRACTED · 17% INFERRED · 0% AMBIGUOUS · INFERRED: 48 edges (avg confidence: 0.8)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `3e493742`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- [[_COMMUNITY_Community 0|Community 0]]
- [[_COMMUNITY_Community 1|Community 1]]
- [[_COMMUNITY_Community 2|Community 2]]
- [[_COMMUNITY_Community 3|Community 3]]
- [[_COMMUNITY_Community 4|Community 4]]
- [[_COMMUNITY_Community 5|Community 5]]
- [[_COMMUNITY_Community 6|Community 6]]
- [[_COMMUNITY_Community 7|Community 7]]
- [[_COMMUNITY_Community 8|Community 8]]

## God Nodes (most connected - your core abstractions)
1. `redis_from_url()` - 33 edges
2. `redis_from_url_async()` - 23 edges
3. `aethon-redis` - 11 edges
4. `Changelog` - 6 edges
5. `_build_sentinel_client()` - 5 edges
6. `test_sentinel_url_returns_master_client()` - 4 edges
7. `test_sentinel_url_with_db_query_param()` - 4 edges
8. `test_sentinel_url_decode_responses()` - 4 edges
9. `test_sentinel_bad_db_raises_valueerror()` - 4 edges
10. `test_sentinel_bad_port_raises_valueerror()` - 4 edges

## Surprising Connections (you probably didn't know these)
- `test_empty_url_returns_none()` --calls--> `redis_from_url_async()`  [INFERRED]
  tests/test_redis_from_url_async.py → src/aethon/redis/client.py
- `test_plain_redis_url()` --calls--> `redis_from_url_async()`  [INFERRED]
  tests/test_redis_from_url_async.py → src/aethon/redis/client.py
- `test_plain_redis_url_decode_responses()` --calls--> `redis_from_url_async()`  [INFERRED]
  tests/test_redis_from_url_async.py → src/aethon/redis/client.py
- `test_malformed_url_raises_valueerror()` --calls--> `redis_from_url_async()`  [INFERRED]
  tests/test_redis_from_url_async.py → src/aethon/redis/client.py
- `test_garbage_url_raises()` --calls--> `redis_from_url_async()`  [INFERRED]
  tests/test_redis_from_url_async.py → src/aethon/redis/client.py

## Communities (12 total, 1 thin omitted)

### Community 0 - "Community 0"
Cohesion: 0.09
Nodes (43): Return a Redis client from *url*, or ``None`` when *url* is empty.      **Error, Return a Redis client from *url*, or ``None`` when *url* is empty.      **Error, redis_from_url(), Unit tests for aethon.redis.redis_from_url., ?db=abc → ValueError from int() conversion., host:badport → ValueError from urllib.parse., /my/master → lstrip('/') produces 'my/master' with slash.      Current behavior:, user:pass@ in sentinel URL is parsed but never forwarded. (+35 more)

### Community 1 - "Community 1"
Cohesion: 0.08
Nodes (38): Return an async Redis client from *url*, or ``None`` when *url* is empty.      A, redis_from_url_async(), Unit tests for aethon.redis.redis_from_url_async.  Mirrors test_redis_from_url.p, ?db=abc -> ValueError from int() conversion., host:badport -> ValueError from urllib.parse., socket_timeout kwarg is forwarded to redis.asyncio.from_url()., socket_connect_timeout is forwarded when not None., socket_connect_timeout=None is NOT passed to redis.asyncio.from_url(). (+30 more)

### Community 2 - "Community 2"
Cohesion: 0.13
Nodes (29): begin, btn, checkVisible(), debounce(), element, end, getCellValue(), header (+21 more)

### Community 3 - "Community 3"
Cohesion: 0.12
Nodes (16): aethon-redis, code:bash (git clone https://gitlab.com/concrain-system/aethon/infra/si), code:toml (# pixi.toml), code:python (from aethon.redis import redis_from_url), code:mermaid (flowchart TD), code:python (from redis.observability import get_observability_instance, ), Configuration, Error handling (+8 more)

### Community 4 - "Community 4"
Cohesion: 0.19
Nodes (13): Integration tests for aethon.redis — real TCP via TcpFakeServer.  These tests ex, redis_from_url returns a Redis instance (redis-py connects lazily)., Set and get a key through the factory-created client., decode_responses=True returns str, not bytes., Custom socket_timeout works for normal operations., After server shutdown, client raises ConnectionError (not hang).      Uses a ded, Empty URL returns None without contacting any server., test_construction_returns_redis_client() (+5 more)

### Community 5 - "Community 5"
Cohesion: 0.18
Nodes (10): [1.0.0] — 2026-05-10, [1.1.0] — 2026-05-30, [1.2.0] — 2026-07-26, Added, Added, Added, Added, Changed (+2 more)

### Community 6 - "Community 6"
Cohesion: 0.29
Nodes (6): _build_sentinel_client(), _build_sentinel_client_async(), Redis client factory — handles redis:// and redis-sentinel:// schemes.  redis-se, Construct an async Sentinel master client with decoupled timeouts., Construct a Sentinel master client with decoupled timeouts., Construct a Sentinel master client with decoupled timeouts.

### Community 7 - "Community 7"
Cohesion: 0.38
Nodes (5): fake_redis_server(), fake_redis_url(), Shared fixtures for aethon-redis tests., Session-scoped TcpFakeServer bound to an auto-assigned port.      Yields the ser, Redis URL pointing at the session-scoped TcpFakeServer.

## Knowledge Gaps
- **62 isolated node(s):** `Sentinel URL returns the master_for() result.`, `?db=N is parsed and forwarded to master_for().`, `decode_responses is forwarded to master_for().`, `?db=abc → ValueError from int() conversion.`, `host:badport → ValueError from urllib.parse.` (+57 more)
  These have ≤1 connection - possible missing edges or undocumented components.
- **1 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `redis_from_url()` connect `Community 0` to `Community 4`, `Community 6`?**
  _High betweenness centrality (0.235) - this node is a cross-community bridge._
- **Why does `redis_from_url_async()` connect `Community 1` to `Community 6`?**
  _High betweenness centrality (0.181) - this node is a cross-community bridge._
- **Why does `_build_sentinel_client()` connect `Community 6` to `Community 0`?**
  _High betweenness centrality (0.014) - this node is a cross-community bridge._
- **Are the 28 inferred relationships involving `redis_from_url()` (e.g. with `test_empty_url_returns_none()` and `test_plain_redis_url()`) actually correct?**
  _`redis_from_url()` has 28 INFERRED edges - model-reasoned connections that need verification._
- **Are the 20 inferred relationships involving `redis_from_url_async()` (e.g. with `test_empty_url_returns_none()` and `test_plain_redis_url()`) actually correct?**
  _`redis_from_url_async()` has 20 INFERRED edges - model-reasoned connections that need verification._
- **What connects `Sentinel URL returns the master_for() result.`, `?db=N is parsed and forwarded to master_for().`, `decode_responses is forwarded to master_for().` to the rest of the system?**
  _62 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `Community 0` be split into smaller, more focused modules?**
  _Cohesion score 0.09 - nodes in this community are weakly interconnected._