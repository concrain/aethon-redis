# aethon-redis

A stateless Redis client factory with safe defaults, plus a handful of atomic Lua operations (compare-and-swap, dedup, counters, guarded stream emit) and a small CLI. Handles `redis://`, `rediss://`, `unix://` and `redis-sentinel://` URLs. Sync and async.

![Python 3.13](https://img.shields.io/badge/python-3.13-blue) ![pixi](https://img.shields.io/badge/built%20with-pixi-yellow) ![coverage 100%](https://img.shields.io/badge/coverage-100%25-brightgreen) ![MIT](https://img.shields.io/badge/license-MIT-green)

## What this solves

`redis.from_url()` with no arguments blocks forever when the server disappears, and Sentinel URLs need a different constructor entirely. Every service ends up with its own slightly different connection code and its own slightly different timeout bug. This package is one function (and its async twin) that every service calls instead, with a 5-second command timeout by default and one URL grammar for plain, TLS, socket and Sentinel deployments.

## Install

```toml
# pixi.toml
[pypi-dependencies]
aethon-redis = { path = "../redis", editable = true }
```

Part of the [aethon sidecar family](https://github.com/concrain/aethon-chassis); the chassis README has a one-command bootstrap that clones every package into the expected layout. Depends on `redis` 7.x.

## Quick start

```python
from aethon.redis import redis_from_url, redis_from_url_async

r = redis_from_url("redis://localhost:6379/0")                  # 5 s command timeout
r = redis_from_url("rediss://secure-host:6380/0")               # TLS
r = redis_from_url("redis-sentinel://sentinel:26379/mymaster?db=0",
                   socket_timeout=10.0, sentinel_socket_timeout=1.0)

with redis_from_url("redis://localhost:6379/0") as r:
    r.set("key", "value")

async with redis_from_url_async("redis://localhost:6379/0") as r:
    await r.set("key", "value")
```

An empty URL returns `None` and logs a warning, so a service can run with Redis deliberately switched off. Any non-empty URL either returns a client or raises; it never returns `None`.

## How it works

```mermaid
flowchart TD
    call["redis_from_url(url, …)"] --> empty{url empty?}
    empty -- yes --> none[warn · return None]
    empty -- no --> scheme{scheme}
    scheme -- "redis:// rediss:// unix://" --> std["redis.from_url(url, timeouts)"]
    scheme -- "redis-sentinel://" --> sent["Sentinel(hosts) · master_for(name)"]
    std --> client[Redis client]
    sent --> client
```

The async variant follows the same path and returns `redis.asyncio.Redis`.

## URL schemes

| Scheme | Example | Result |
|---|---|---|
| `redis://` | `redis://localhost:6379/0` | plain connection |
| `rediss://` | `rediss://host:6380/0` | TLS |
| `unix://` | `unix:///var/run/redis.sock?db=0` | Unix socket |
| `redis-sentinel://` | `redis-sentinel://host:26379/mymaster?db=0` | master client via Sentinel discovery |
| empty string | `""` | `None`, with a warning |

## Configuration

| Parameter | Default | Meaning |
|---|---|---|
| `decode_responses` | `False` | return `str` instead of `bytes` |
| `socket_timeout` | `5.0` s | command timeout; the reason this factory exists |
| `socket_connect_timeout` | `None` → `socket_timeout` | connection establishment timeout |
| `sentinel_socket_timeout` | `None` → `socket_timeout` | Sentinel discovery timeout; ignored for other schemes |

If you need a blocking socket with no timeout, call `redis.from_url()` yourself; this factory is deliberately safe by default.

## Errors

| Situation | Result |
|---|---|
| empty URL | `None` + `WARNING` |
| malformed URL | `ValueError` |
| server unreachable | `redis.exceptions.ConnectionError` |
| Sentinel cannot find the master | `redis.sentinel.MasterNotFoundError` |

## Atomic operations (`aethon.redis.ops`)

A few Lua-backed helpers that services kept rewriting. Each runs as one `EVALSHA`, so it is atomic across replicas.

| Function | What it does |
|---|---|
| `cas_hash_field(r, key, field, expected, new)` | compare-and-swap one hash field |
| `dedup(r, key, ttl=86400)` | `True` the first time a key is seen inside `ttl`, `False` after |
| `counter(r, key, field=None, by=1)` | atomic increment on a string or hash field |
| `delete(r, keys)` | delete many keys in one round trip |
| `emit(r, hash_key, stream_key, fields, event, …)` | validate an event against its JSON Schema, step the owning state machine, then write the hash fields and `XADD` the event in one script, only if the status has not moved underneath you (`EventRejected` otherwise) |

`emit` expects the schema and machine files under `$AETHON_SCHEMAS_DIR`; the other four need nothing.

## CLI

The package installs `aethon-redis`, a thin wrapper for shell scripts: plain verbs pass straight through (`aethon-redis get key`), the operations above are composite commands (`aethon-redis dedup key 3600`), and `--batch` sends one command per stdin line in a single round trip.

## Development

```bash
pixi install
pixi run test        # pytest against fakeredis (TcpFakeServer); no Redis needed
pixi run lint        # ruff
pixi run typecheck   # pyright
```

## License

MIT. See [LICENSE](LICENSE).
