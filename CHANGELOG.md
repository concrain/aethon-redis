# Changelog

## [1.6.0]

`seen` leaves the package: it is a pipe of `SADD` per member and one `EXPIRE`, done by the brain's bridge over `redis-cli` (rules/redis-client-by-caller-shape.md); the Lua file goes with it.

## [1.4.1] — 2026-12-15

sets render one member per line


## [1.4.0] — 2026-12-15

phase 5: emit keeps the index sets (--index)


## [1.3.1] — 2026-12-14

### Fixed

- `batch` accepts STRLEN, HSTRLEN and the other read commands the brain index verifier sends.

## [1.3.0] — 2026-12-14

### Added

- `aethon.redis.ops`: emit, cas_hash_field, dedup, seen, delete, counter; the Lua lives in the package.
- `aethon-redis` CLI: passthrough commands, the composite operations, `batch`, `scan`; `--target brain|workflow`.

## [1.2.0] — 2026-07-26

### Added

- **Async factory** — `redis_from_url_async()` mirrors `redis_from_url()` for `redis.asyncio` clients. Same URL parsing, error contract, and timeout defaults. Returns `redis.asyncio.Redis` instead of `redis.Redis`. (EPIC-PSI-03)
- **Async sentinel** — `_build_sentinel_client_async()` handles `redis-sentinel://` scheme with `redis.asyncio.sentinel.Sentinel`. (EPIC-PSI-03)
- **Async exports** — `redis_from_url_async` added to `__init__.py` `__all__`. (EPIC-PSI-03)
- **Async test suite** — 20 tests in `test_redis_from_url_async.py` mirroring sync suite. 100% coverage maintained. (EPIC-PSI-03)

## [1.1.0] — 2026-05-30

### Added

- **Timeout kwargs** — `socket_timeout`, `socket_connect_timeout`, and `sentinel_socket_timeout` parameters on `redis_from_url()`. Safe default `socket_timeout=5.0` prevents redis-py from blocking forever on server failure. Sentinel discovery timeout decoupled from master command timeout. (Stories 5a, 5b)
- **Integration tests** — 6 end-to-end tests using `fakeredis.TcpFakeServer` (construction, round trip, decode_responses, custom timeout, server shutdown, empty URL). No running Redis required. (Story 6)
- **Error contract tests** — malformed URL, bad sentinel db/port, slash in master name, credential discard, TLS/unix fallthrough, None input. (Story 10b)
- **Error contract docstring** — comprehensive docstring on `redis_from_url()` documenting return/raise behavior for every URL variant. (Story 10a)
- **OTel plan** — documented that redis-py 7.x OTel activation belongs in `aethon-otel-python`, not in this factory. (Story 1)

### Changed

- README rewritten for v1.1.0 API: usage examples, mermaid flowchart, configuration table, error handling table, observability section.
- Python pin enforced: `python = "3.13.*"` in pixi.toml (§27).

## [1.0.0] — 2026-05-10

### Added

- `redis_from_url(url)` — factory function handling `redis://`, `rediss://`, `unix://`, and `redis-sentinel://` schemes.
- Empty URL returns `None` with `WARNING` log (Redis intentionally disabled).
- Sentinel path: parses `redis-sentinel://host:port/master_name?db=N`, constructs `Sentinel`, returns master client.
- `pkgutil.extend_path` namespace init for `aethon` namespace package.
- `py.typed` marker for PEP 561 type stub support.
- Unit tests (22 tests, 100% coverage).
