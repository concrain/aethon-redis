"""`aethon-redis [--url URL | --target brain|workflow] COMMAND ARGS...`: the one Redis client the brain's scripts call."""

from __future__ import annotations

import base64
import os
import shlex
import sys
from typing import Any

from aethon.redis import ops
from aethon.redis.client import redis_from_url

TARGETS = {"brain": "BRAIN_REDIS_URL", "workflow": "GITLAB_REDIS_URL"}
PASSTHROUGH = {
    "get", "set", "getex", "del", "exists", "ttl", "type", "expire", "incr", "incrby",
    "hget", "hset", "hgetall", "hdel", "hlen", "hkeys", "hincrby", "hexists", "hmget",
    "sadd", "srem", "smembers", "sismember", "scard",
    "xadd", "xrange", "xrevrange", "xlen", "xread", "xgroup", "xreadgroup", "xack", "xpending", "xinfo",
    "lpush", "rpush", "lrange", "llen", "lpop", "rpop", "ping", "keys", "mget", "info", "dbsize",
    "strlen", "hstrlen", "hsetnx", "setex", "setnx", "pexpire", "pttl", "persist", "rename", "append", "getset",
    "zadd", "zrange", "zcard", "zrem", "zscore", "smismember", "srandmember", "xdel", "xtrim", "time", "echo", "object",
}
COMPOSITE = {"emit", "cas-hash", "dedup", "seen", "delete", "counter", "batch", "scan"}
USAGE = "usage: aethon-redis [--url URL | --target brain|workflow] COMMAND ARGS...\n  commands: " + " ".join(sorted(PASSTHROUGH | COMPOSITE))


def connect(argv: list[str]):
    url = None
    while argv and argv[0].startswith("--"):
        opt = argv.pop(0)
        if opt == "--url":
            url = argv.pop(0)
        elif opt == "--target":
            url = os.environ.get(TARGETS[argv.pop(0)])
        elif opt == "--raw":
            pass
        elif opt == "--help":
            print(USAGE)
            raise SystemExit(0)
        else:
            raise SystemExit(f"aethon-redis: unknown option {opt}\n{USAGE}")
    url = url or os.environ.get("BRAIN_REDIS_URL")
    if not url:
        raise SystemExit("aethon-redis: no --url, --target or BRAIN_REDIS_URL")
    return redis_from_url(url, decode_responses=True), argv


def batch(r, lines: list[str]) -> list[Any]:  # one passthrough command per line, one round-trip
    pipe = r.pipeline(transaction=False)
    for line in lines:
        words = shlex.split(line)
        if not words:
            continue
        if words[0].lower() not in PASSTHROUGH:
            raise ValueError(f"batch: {words[0]} is not a passthrough command")
        pipe.execute_command(words[0].upper(), *words[1:])
    return pipe.execute()


def composite(r, cmd: str, args: list[str]) -> tuple[Any, int]:
    if cmd == "scan":
        return sorted(r.scan_iter(match=args[0] if args else "*", count=1000)), 0
    if cmd == "batch":
        return [render(x) for x in batch(r, sys.stdin.read().splitlines())], 0
    if cmd == "emit":
        hash_key, stream_key, *rest = args
        fields, lookup, index, event, mode = {}, [], [], {}, "fields"
        it = iter(rest)
        for a in it:
            if a == "--lookup":
                mode = "lookup"
            elif a == "--index":
                mode = "index"
            elif a == "--":
                mode = "event"
            elif mode == "lookup":
                lookup.append(a)
            elif mode == "index":
                index.append((a, next(it)))
            else:
                (fields if mode == "fields" else event)[a] = value(next(it))
        return ops.emit(r, hash_key, stream_key, fields, event, lookup, index), 0
    if cmd == "cas-hash":
        out = ops.cas_hash_field(r, *args[:4])
        return out, {"OK": 0, "FIELD_ABSENT": 3}.get(out, 2)
    if cmd == "dedup":
        new = ops.dedup(r, args[0], int(args[1]) if len(args) > 1 else 86400)
        return ("NEW" if new else "DUPLICATE"), (0 if new else 2)
    if cmd == "seen":
        return ops.seen(r, args[0], args[1:]), 0
    if cmd == "delete":
        return ops.delete(r, args), 0
    if cmd == "counter":
        key, *rest = args
        field = rest[0] if rest and not rest[0].lstrip("-").isdigit() else None
        by = int(rest[-1]) if rest and rest[-1].lstrip("-").isdigit() else 1
        return ops.counter(r, key, field, by), 0
    raise SystemExit(f"aethon-redis: unknown command {cmd}")  # pragma: no cover


def value(v: str) -> str:  # b64:... carries a value shell quoting would mangle
    return base64.b64decode(v[4:]).decode() if v.startswith("b64:") else v


def render(v: Any) -> str:
    if v is None:
        return ""
    if isinstance(v, bool):
        return "1" if v else "0"
    if isinstance(v, dict):
        return "\n".join(f"{k}\n{val}" for k, val in v.items())
    if isinstance(v, (set, frozenset)):
        return "\n".join(render(x) for x in sorted(v))
    if isinstance(v, (list, tuple)):
        return "\n".join(render(x) for x in v)
    return str(v)


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    r, argv = connect(argv)
    if not argv:
        print(USAGE, file=sys.stderr)
        return 1
    cmd, args = argv[0].lower(), argv[1:]
    try:
        if cmd in COMPOSITE:
            out, rc = composite(r, cmd, args)
        elif cmd == "ping":
            out, rc = ("PONG" if r.ping() else ""), 0
        elif cmd in PASSTHROUGH:
            out, rc = r.execute_command(cmd.upper(), *args), 0
        else:
            print(f"aethon-redis: unknown command {argv[0]}\n{USAGE}", file=sys.stderr)
            return 1
    except Exception as e:  # deliberate-suppress: the caller sees the Redis error, not a traceback
        print(f"aethon-redis: {e}", file=sys.stderr)
        return 1
    text = render(out)
    if text:
        print(text)
    return rc


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
