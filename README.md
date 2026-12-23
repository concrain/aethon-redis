---
module: infra/sidecar/redis
type: library
owner: god-node
depends: []
consumers: [infra/sidecar/circuit-breaker, infra/sidecar/heartbeat, infra/sidecar/idempotent-consumer, infra/sidecar/idempotent-producer, infra/sidecar/state-machine, infra/sidecar/stream-consumer]
related: [rules:rule:brain-redis-hard-dependency, rules:rule:test-coverage-gates]
last-verified: 2026-12-22T18:41:21Z
---

# aethon-redis

Redis connection factory. Two functions (sync + async), safe defaults, handles both
plain Redis and Sentinel URLs. Tier 1 — every service that touches Redis imports this package.

---

## Local development

```bash
git clone https://github.com/concrain/aethon-redis.git
cd redis
pixi install -e dev
pixi run -e dev test       # 48 tests, 100% coverage
pixi run -e dev lint       # ruff
pixi run -e dev typecheck  # pyright
```

No sibling repos required. No running Redis required — tests use `fakeredis.TcpFakeServer`.

---

## Install

This package is part of the aethon sidecar family. Clone it beside the other packages with the one-command bootstrap in the [aethon-chassis README](https://github.com/concrain/aethon-chassis#workspace-layout), then add it to your `pixi.toml` as a path dependency:

```toml
[pypi-dependencies]
aethon-redis = { path = "../redis", editable = true }
```

Or take it through the chassis, which re-exports every sidecar from one install:

```toml
[pypi-dependencies]
aethon-chassis = { path = "../chassis", editable = true }
```

Source: https://github.com/concrain/aethon-redis

---

## Usage

```python
from aethon.redis import redis_from_url, redis_from_url_async

# --- Sync ---

# Plain redis:// — safe 5.0s default timeout
client = redis_from_url("redis://localhost:6379/0")

# Custom timeouts (manager use case: 10s command, 1s connect)
client = redis_from_url(
    "redis://localhost:6379/0",
    socket_timeout=10.0,
    socket_connect_timeout=1.0,
)

# Sentinel with decoupled discovery timeout
client = redis_from_url(
    "redis-sentinel://sentinel-host:26379/mymaster?db=0",
    socket_timeout=10.0,
    sentinel_socket_timeout=1.0,
)

# TLS
client = redis_from_url("rediss://secure-host:6380/0")

# Empty URL → None + WARNING logged (not a crash)
client = redis_from_url("")  # returns None

# Connection lifecycle — close when done
with redis_from_url("redis://localhost:6379/0") as client:
    client.set("key", "value")

# --- Async ---

# Same API, returns redis.asyncio.Redis instead of redis.Redis
async_client = redis_from_url_async("redis://localhost:6379/0")

# Async sentinel
async_client = redis_from_url_async(
    "redis-sentinel://sentinel-host:26379/mymaster?db=0",
    socket_timeout=10.0,
    sentinel_socket_timeout=1.0,
)

# Close when done
async with redis_from_url_async("redis://localhost:6379/0") as client:
    await client.set("key", "value")
```

---

## How it works

```mermaid
flowchart TD
    A([redis_from_url / redis_from_url_async]) --> B{url empty?}
    B -- yes --> C[log WARNING\nreturn None]
    B -- no --> D{scheme?}
    D -- redis-sentinel:// --> E[parse host, port,\nmaster_name, db]
    E --> F{sync or async?}
    F -- sync --> G[_build_sentinel_client\nSentinel + master_for]
    F -- async --> H[_build_sentinel_client_async\nAsyncSentinel + master_for]
    G --> K([Redis / AsyncRedis client])
    H --> K
    D -- "redis:// / rediss:// / unix://" --> I{sync or async?}
    I -- sync --> J[redis.from_url]
    I -- async --> L[redis.asyncio.from_url]
    J --> K
    L --> K
```

---

## The door: `aethon.redis.ops.emit`

`emit(r, hash_key, stream_key, fields, event)` is the one write path of `initiative:stream` (CLI: `aethon-redis emit`). It validates the event against `$AETHON_SCHEMAS_DIR/<event_type>/v1/schema.json`, then steps the aggregate's machine: `$AETHON_SCHEMAS_DIR/machines/<phase|initiative>/v1/machine.yaml`, rendered by the brain from its `state/machines` tables, the first state the initial one; a phase event carries `phase_id`, an initiative event does not; `phase_proposed` births the phase at `proposed`. One Lua then writes `status` and the hash fields and XADDs the row, only if `status` still equals what the door read (`STALE_STATUS`: one re-read, then the error reaches the caller). An event with no row in its machine is `EventRejected` and nothing is written. The caller's own `status` field is ignored: the table decides.

## URL schemes

| Scheme | Example | Behaviour |
|--------|---------|-----------|
| `redis://` | `redis://localhost:6379/0` | Delegated to `redis.from_url()` |
| `rediss://` | `rediss://secure-host:6380/0` | TLS, delegated to `redis.from_url()` |
| `unix://` | `unix:///var/run/redis.sock?db=0` | Unix socket, delegated to `redis.from_url()` |
| `redis-sentinel://` | `redis-sentinel://host:26379/mymaster?db=0` | Constructs `Sentinel`, returns master client |
| _(empty)_ | `""` | Logs `WARNING`, returns `None` |

---

## Configuration

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `url` | `str` | — | Redis connection URL. Must be `str` — `None` is not supported. |
| `decode_responses` | `bool` | `False` | Decode all responses to `str` |
| `socket_timeout` | `float` | `5.0` | Command timeout (seconds). Without this, redis-py blocks forever on server failure. |
| `socket_connect_timeout` | `float \| None` | `None` | Connection establishment timeout. `None` falls back to `socket_timeout`. |
| `sentinel_socket_timeout` | `float \| None` | `None` | Sentinel discovery timeout. `None` falls back to `socket_timeout`. Ignored for non-sentinel URLs. |

**Timeout notes:**
- `socket_connect_timeout=None` falls back to `socket_timeout` in redis-py. Passing only
  `socket_timeout=10.0` silently sets both command and connect timeout to 10.0.
- Sync timeouts above 2.0s risk freezing an async event loop.
- Callers needing blocking sockets (no timeout) must use `redis.from_url()` directly — the
  factory's job is to be safe by default.

---

## Error handling

| Scenario | Returns / Raises |
|----------|-----------------|
| Empty URL | Returns `None`, logs `WARNING` — callers must handle `None` |
| Invalid URL (bad scheme, port) | `ValueError` — parsing failure |
| Unreachable server | `redis.exceptions.ConnectionError` — valid URL, server down |
| Sentinel unreachable | `redis.sentinel.MasterNotFoundError` |
| Sentinel bad db/port | `ValueError` — from this package's own URL parsing |

**Contract:** `None` = Redis intentionally disabled. Exception = misconfigured or unreachable.
Any non-empty URL either returns a `Redis` instance or raises — never `None`.

---

## Observability (OTel)

redis-py 7.x ships built-in OpenTelemetry support (`redis.observability`):
command metrics, connection pool utilization, and latency histograms.
Activation is a global singleton — not per-client:

```python
from redis.observability import get_observability_instance, OTelConfig
get_observability_instance().init(OTelConfig())
```

This does not belong in `aethon-redis`. The factory creates clients; it is uninvolved
in observability wiring. Activation belongs in `aethon-otel-python` v2.0.0
`init_telemetry()` (ADR-062).

---

## Knowledge graph

Structural dependency graph generated by graphify:
`graphify-out/GRAPH_REPORT.md`

Run to refresh: `/graphify` in Claude Code from repo root.

---

## References

- ADR: extracted per §22 SSOT rule, DEV-207
- `brain/architecture/SSOT-REGISTRY.md` — canonical homes registry


Last verified: 2026-08-24

## License

MIT. See [LICENSE](LICENSE).
