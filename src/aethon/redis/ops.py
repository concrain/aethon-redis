"""Atomic state operations on Redis; the Lua lives here and nowhere else. `emit` is the one door of initiative:stream: every event is validated against its schema (infra/sidecar/schemas/<event_type>/v1, AETHON_SCHEMAS_DIR) and steps its aggregate's machine (schemas/machines/<name>/v1/machine.yaml, the first state the initial one) before the Lua writes status and the row under one CAS."""

from __future__ import annotations

import os
import secrets
from importlib.resources import files
from pathlib import Path
from typing import Any

import yaml
from aethon_schema_validator import validate_by_name
from aethon_state_machine import StateMachineEngine
from redis import Redis, ResponseError


def _lua(name: str) -> str:
    return files("aethon.redis.lua").joinpath(f"{name}.lua").read_text()


EMIT, CAS_HASH_FIELD, DEDUP = (_lua(n) for n in ("emit", "cas_hash_field", "dedup"))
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


class EventRejected(ValueError):  # an event that is not what its schema says, or one its machine has no row for; nothing was written
    pass


MACHINES = ("phase", "initiative")
BIRTHS = {"phase_proposed": "phase"}  # an event that creates its aggregate in the machine's first state and steps nothing
_MACHINES: dict[Path, tuple[StateMachineEngine, str, frozenset[str]]] = {}


def machine(name: str) -> tuple[StateMachineEngine, str, frozenset[str]]:  # the engine, its first state, its triggers; loaded once per rendered file
    path = Path(os.environ["AETHON_SCHEMAS_DIR"]) / "machines" / name / "v1" / "machine.yaml"
    if path not in _MACHINES:
        table = yaml.safe_load(path.read_text())
        _MACHINES[path] = (StateMachineEngine.from_dict(table), table["states"][0], frozenset(row["trigger"] for row in table["transitions"]))
    return _MACHINES[path]


def machine_for(event: dict[str, str]) -> str | None:  # the machine whose table names the event; a phase event carries phase_id, an initiative event does not
    name = event["event_type"]
    if name in BIRTHS:
        return BIRTHS[name]
    owners = [m for m in MACHINES if name in machine(m)[2]]
    if "phase" in owners and not event.get("phase_id"):
        owners.remove("phase")
    return owners[0] if owners else None


def _ctx(event: dict[str, str]) -> dict[str, Any]:
    return {k: {"true": True, "false": False}.get(v, v) for k, v in event.items()}


def step(r: Redis, hash_key: str, event: dict[str, str]) -> tuple[str | None, str | None]:  # (the status read, the status to write); (None, None) when no machine owns the event
    owner = machine_for(event)
    if owner is None:
        return None, None
    engine, first, _ = machine(owner)
    current = _s(r.hget(hash_key, "status"))
    if event["event_type"] in BIRTHS:
        return current, current or first
    result = engine.transition(current or first, event["event_type"], _ctx(event))
    if result.action == "NoOp":
        raise EventRejected(f"{event['event_type']} from {current or first}: no row in the {owner} machine")
    return current, result.next_state


def validate_event(event: dict[str, str]) -> dict[str, str]:  # the event's own schema, named by its event_type; a missing name or a failing field is refused before any write
    name = event.get("event_type", "")
    if not name:
        raise EventRejected("event has no event_type")
    result = validate_by_name(event, name, "v1")
    if not result.valid:
        raise EventRejected(f"{name}: " + "; ".join(result.errors))
    return event


def emit(r: Redis, hash_key: str, stream_key: str, fields: dict[str, str], event: dict[str, str], lookup: list[str] | None = None, index: list[tuple[str, str]] | None = None) -> str:
    event = validate_event(with_trace(event))
    for attempt in (1, 2):  # the Lua refuses a status that moved between the read and the write; one re-read, then the caller hears it
        expected, dest = step(r, hash_key, event)
        hset = dict(fields, status=dest) if dest is not None else dict(fields)
        argv: list[str] = [x for kv in hset.items() for x in kv]
        if dest is not None:
            argv += ["__EXPECT__", expected or ""]
        if index:
            argv += ["__INDEX__", *[x for kv in index for x in kv]]
        if lookup:
            argv += ["__LOOKUP__", *lookup]
        argv += ["__XADD__", *[x for kv in event.items() for x in kv]]
        try:
            return _s(_run(r, EMIT, [hash_key, stream_key], argv))
        except ResponseError as e:
            if "STALE_STATUS" not in str(e) or attempt == 2:
                raise


def cas_hash_field(r: Redis, key: str, field: str, expected: str, new: str) -> str:
    return _s(_run(r, CAS_HASH_FIELD, [key], [field, expected, new]))


def dedup(r: Redis, key: str, ttl: int = 86400) -> bool:
    return int(_run(r, DEDUP, [key], [ttl])) == 1


def delete(r: Redis, keys: list[str]) -> int:
    return int(r.delete(*keys)) if keys else 0


def counter(r: Redis, key: str, field: str | None = None, by: int = 1) -> int:
    return int(r.hincrby(key, field, by) if field else r.incrby(key, by))


def _s(v: Any) -> Any:
    return v.decode() if isinstance(v, bytes) else v
