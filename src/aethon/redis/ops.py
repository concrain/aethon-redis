"""Atomic state operations on Redis; the Lua lives here and nowhere else."""

from __future__ import annotations

import secrets
from importlib.resources import files
from typing import Any

from redis import Redis


def _lua(name: str) -> str:
    return files("aethon.redis.lua").joinpath(f"{name}.lua").read_text()


EMIT, CAS_HASH_FIELD, DEDUP, SEEN = (_lua(n) for n in ("emit", "cas_hash_field", "dedup", "seen"))
_SHA: dict[tuple[int, str], str] = {}


def _run(r: Redis, lua: str, keys: list[str], args: list) -> Any:  # script_load once per client, then EVALSHA
    k = (id(r), lua)
    if k not in _SHA:
        _SHA[k] = _s(r.script_load(lua))
    return r.evalsha(_SHA[k], len(keys), *keys, *args)


def with_trace(event: dict[str, str]) -> dict[str, str]:  # trace_id (32 hex) and a W3C traceparent on every event, minted here when no span published it
    e = dict(event)
    e.setdefault("trace_id", secrets.token_hex(16))
    e.setdefault("traceparent", f"00-{e['trace_id']}-{secrets.token_hex(8)}-01")
    return e


def emit(r: Redis, hash_key: str, stream_key: str, fields: dict[str, str], event: dict[str, str], lookup: list[str] | None = None, index: list[tuple[str, str]] | None = None) -> str:
    event = with_trace(event)
    argv: list[str] = [x for kv in fields.items() for x in kv]
    if index:
        argv += ["__INDEX__", *[x for kv in index for x in kv]]
    if lookup:
        argv += ["__LOOKUP__", *lookup]
    argv += ["__XADD__", *[x for kv in event.items() for x in kv]]
    return _s(_run(r, EMIT, [hash_key, stream_key], argv))


def cas_hash_field(r: Redis, key: str, field: str, expected: str, new: str) -> str:
    return _s(_run(r, CAS_HASH_FIELD, [key], [field, expected, new]))


def dedup(r: Redis, key: str, ttl: int = 86400) -> bool:
    return int(_run(r, DEDUP, [key], [ttl])) == 1


def seen(r: Redis, set_key: str, ids: list[str]) -> list[str]:
    return [_s(x) for x in _run(r, SEEN, [set_key], ids)]


def delete(r: Redis, keys: list[str]) -> int:
    return int(r.delete(*keys)) if keys else 0


def counter(r: Redis, key: str, field: str | None = None, by: int = 1) -> int:
    return int(r.hincrby(key, field, by) if field else r.incrby(key, by))


def _s(v: Any) -> Any:
    return v.decode() if isinstance(v, bytes) else v
