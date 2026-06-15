# Graph Report - redis  (2026-06-14)

## Corpus Check
- 10 files · ~7,537 words
- Verdict: corpus is large enough that graph structure adds value.

## Summary
- 125 nodes · 146 edges · 25 communities (9 shown, 16 thin omitted)
- Extraction: 81% EXTRACTED · 19% INFERRED · 0% AMBIGUOUS · INFERRED: 28 edges (avg confidence: 0.8)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `0c1016de`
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
- [[_COMMUNITY_Community 9|Community 9]]
- [[_COMMUNITY_Community 10|Community 10]]
- [[_COMMUNITY_Community 11|Community 11]]
- [[_COMMUNITY_Community 12|Community 12]]
- [[_COMMUNITY_Community 13|Community 13]]
- [[_COMMUNITY_Community 14|Community 14]]
- [[_COMMUNITY_Community 15|Community 15]]
- [[_COMMUNITY_Community 16|Community 16]]
- [[_COMMUNITY_Community 17|Community 17]]
- [[_COMMUNITY_Community 18|Community 18]]
- [[_COMMUNITY_Community 19|Community 19]]
- [[_COMMUNITY_Community 20|Community 20]]
- [[_COMMUNITY_Community 21|Community 21]]
- [[_COMMUNITY_Community 22|Community 22]]
- [[_COMMUNITY_Community 23|Community 23]]

## God Nodes (most connected - your core abstractions)
1. `redis_from_url()` - 31 edges
2. `aethon-redis` - 11 edges
3. `test_sentinel_url_returns_master_client()` - 3 edges
4. `test_sentinel_url_with_db_query_param()` - 3 edges
5. `test_sentinel_url_decode_responses()` - 3 edges
6. `test_sentinel_bad_db_raises_valueerror()` - 3 edges
7. `test_sentinel_bad_port_raises_valueerror()` - 3 edges
8. `test_sentinel_slash_in_master_name()` - 3 edges
9. `test_sentinel_credentials_silently_discarded()` - 3 edges
10. `test_rediss_tls_falls_through_to_redis_from_url()` - 3 edges

## Surprising Connections (you probably didn't know these)
- `test_empty_url_returns_none()` --calls--> `redis_from_url()`  [INFERRED]
  tests/test_redis_from_url.py → src/aethon/redis/client.py
- `test_malformed_url_raises_valueerror()` --calls--> `redis_from_url()`  [INFERRED]
  tests/test_redis_from_url.py → src/aethon/redis/client.py
- `test_garbage_url_raises()` --calls--> `redis_from_url()`  [INFERRED]
  tests/test_redis_from_url.py → src/aethon/redis/client.py
- `test_plain_redis_url()` --calls--> `redis_from_url()`  [INFERRED]
  tests/test_redis_from_url.py → src/aethon/redis/client.py
- `test_plain_redis_url_decode_responses()` --calls--> `redis_from_url()`  [INFERRED]
  tests/test_redis_from_url.py → src/aethon/redis/client.py

## Communities (25 total, 16 thin omitted)

### Community 0 - "Community 0"
Cohesion: 0.07
Nodes (24): begin, btn, element, end, getCellValue(), header, helpCheck, line_height (+16 more)

### Community 1 - "Community 1"
Cohesion: 0.12
Nodes (16): aethon-redis, code:bash (git clone https://gitlab.com/concrain-system/aethon/infra/ap), code:toml (# pixi.toml), code:python (from aethon.redis import redis_from_url), code:mermaid (flowchart TD), code:python (from redis.observability import get_observability_instance, ), Configuration, Error handling (+8 more)

### Community 2 - "Community 2"
Cohesion: 0.14
Nodes (13): Integration tests for aethon.redis — real TCP via TcpFakeServer.  These tests ex, redis_from_url returns a Redis instance (redis-py connects lazily)., Set and get a key through the factory-created client., decode_responses=True returns str, not bytes., Custom socket_timeout works for normal operations., After server shutdown, client raises ConnectionError (not hang).      Uses a ded, Empty URL returns None without contacting any server., test_construction_returns_redis_client() (+5 more)

### Community 3 - "Community 3"
Cohesion: 0.29
Nodes (6): Unit tests for aethon.redis.redis_from_url., unix:// is not filtered — passes through to redis.from_url()., test_empty_url_returns_none(), test_garbage_url_raises(), test_malformed_url_raises_valueerror(), test_unix_socket_falls_through_to_redis_from_url()

### Community 4 - "Community 4"
Cohesion: 0.29
Nodes (6): [1.0.0] — 2026-05-10, [1.1.0] — 2026-05-30, Added, Added, Changed, Changelog

### Community 5 - "Community 5"
Cohesion: 0.33
Nodes (6): Return a Redis client from *url*, or ``None`` when *url* is empty.      **Error, redis_from_url(), user:pass@ in sentinel URL is parsed but never forwarded., test_plain_redis_url(), test_plain_redis_url_decode_responses(), test_sentinel_credentials_silently_discarded()

### Community 6 - "Community 6"
Cohesion: 0.33
Nodes (5): fake_redis_server(), fake_redis_url(), Shared fixtures for aethon-redis tests., Session-scoped TcpFakeServer bound to an auto-assigned port.      Yields the ser, Redis URL pointing at the session-scoped TcpFakeServer.

### Community 7 - "Community 7"
Cohesion: 0.5
Nodes (3): _build_sentinel_client(), Redis client factory — handles redis:// and redis-sentinel:// schemes.  redis-se, Construct a Sentinel master client with decoupled timeouts.

## Knowledge Gaps
- **66 isolated node(s):** `Unit tests for aethon.redis.redis_from_url.`, `Sentinel URL returns the master_for() result.`, `?db=N is parsed and forwarded to master_for().`, `decode_responses is forwarded to master_for().`, `?db=abc → ValueError from int() conversion.` (+61 more)
  These have ≤1 connection - possible missing edges or undocumented components.
- **16 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `redis_from_url()` connect `Community 5` to `Community 2`, `Community 3`, `Community 7`, `Community 9`, `Community 10`, `Community 11`, `Community 12`, `Community 13`, `Community 14`, `Community 15`, `Community 16`, `Community 17`, `Community 18`, `Community 19`, `Community 20`, `Community 21`, `Community 22`, `Community 23`?**
  _High betweenness centrality (0.163) - this node is a cross-community bridge._
- **Why does `test_construction_returns_redis_client()` connect `Community 2` to `Community 5`?**
  _High betweenness centrality (0.010) - this node is a cross-community bridge._
- **Are the 28 inferred relationships involving `redis_from_url()` (e.g. with `test_empty_url_returns_none()` and `test_plain_redis_url()`) actually correct?**
  _`redis_from_url()` has 28 INFERRED edges - model-reasoned connections that need verification._
- **What connects `Unit tests for aethon.redis.redis_from_url.`, `Sentinel URL returns the master_for() result.`, `?db=N is parsed and forwarded to master_for().` to the rest of the system?**
  _66 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `Community 0` be split into smaller, more focused modules?**
  _Cohesion score 0.07 - nodes in this community are weakly interconnected._
- **Should `Community 1` be split into smaller, more focused modules?**
  _Cohesion score 0.12 - nodes in this community are weakly interconnected._
- **Should `Community 2` be split into smaller, more focused modules?**
  _Cohesion score 0.14 - nodes in this community are weakly interconnected._