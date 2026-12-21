"""ops and the CLI against the fake server."""

import os
import re

import pytest

from aethon.redis import ops
from aethon.redis.cli import main, render
from aethon.redis.client import redis_from_url


SCHEMAS = os.path.join(os.path.dirname(__file__), "..", "..", "schemas")
PUSHED = {"event_type": "pushed", "repo": "g/r", "ref": "main", "sha": "abc", "source": "ship", "initiative": ""}


@pytest.fixture(autouse=True)
def _schemas(monkeypatch):
    monkeypatch.setenv("AETHON_SCHEMAS_DIR", SCHEMAS)


@pytest.fixture()
def r(fake_redis_url):
    client = redis_from_url(fake_redis_url, decode_responses=True)
    client.flushdb()
    return client


def test_emit_hset_lookup_xadd(r):
    entry = ops.emit(r, "h", "s", {"status": "built"}, dict(PUSHED), lookup=["status"])
    assert "-" in entry
    assert r.hget("h", "status") == "built"
    ((_, fields),) = r.xrange("s")
    assert {k: fields[k] for k in ("event_type", "status")} == {"event_type": "pushed", "status": "built"}
    assert re.fullmatch(r"[0-9a-f]{32}", fields["trace_id"]) and fields["traceparent"] == f"00-{fields['trace_id']}-{fields['traceparent'][36:52]}-01"


def test_emit_lookup_missing_is_an_error(r):
    with pytest.raises(Exception, match="LOOKUP_EMPTY"):
        ops.emit(r, "h", "s", {}, dict(PUSHED), lookup=["absent"])


def test_emit_refuses_an_event_its_schema_rejects(r):
    with pytest.raises(ops.EventRejected, match="pushed: .*sha"):
        ops.emit(r, "h", "s", {"status": "x"}, {"event_type": "pushed", "repo": "g/r", "ref": "main", "source": "ship", "initiative": ""})
    with pytest.raises(ops.EventRejected, match="no event_type"):
        ops.emit(r, "h", "s", {}, {"repo": "g/r"})
    with pytest.raises(ops.EventRejected, match="Additional properties"):
        ops.emit(r, "h", "s", {}, dict(PUSHED, new_status="merged"))
    assert r.exists("h") == 0 and r.xlen("s") == 0


def test_cas_hash_field(r):
    assert ops.cas_hash_field(r, "h", "status", "a", "b") == "FIELD_ABSENT"
    r.hset("h", "status", "a")
    assert ops.cas_hash_field(r, "h", "status", "a", "b") == "OK"
    assert ops.cas_hash_field(r, "h", "status", "a", "c") == "CAS_MISMATCH:b"


def test_dedup(r):
    assert ops.dedup(r, "d", 10) is True
    assert ops.dedup(r, "d", 10) is False
    assert 0 < r.ttl("d") <= 10


def test_delete_and_counter(r):
    r.set("a", 1)
    r.set("b", 1)
    assert ops.delete(r, ["a", "b", "c"]) == 2
    assert ops.delete(r, []) == 0
    assert ops.counter(r, "n") == 1
    assert ops.counter(r, "n", by=5) == 6
    assert ops.counter(r, "h", "hits") == 1


@pytest.fixture(autouse=True)
def _clean(fake_redis_url):
    redis_from_url(fake_redis_url).flushdb()


def test_cli_passthrough(fake_redis_url, capsys):
    assert main(["--url", fake_redis_url, "SET", "k", "v", "EX", "100"]) == 0
    assert main(["--url", fake_redis_url, "get", "k"]) == 0
    assert capsys.readouterr().out.strip().splitlines()[-1] == "v"
    assert main(["--url", fake_redis_url, "GET", "missing"]) == 0
    assert capsys.readouterr().out == ""
    main(["--url", fake_redis_url, "HSET", "h", "f", "1"])
    main(["--url", fake_redis_url, "HGETALL", "h"])
    assert capsys.readouterr().out.splitlines()[-2:] == ["f", "1"]


def test_cli_composite_exit_codes(fake_redis_url, capsys):
    assert main(["--url", fake_redis_url, "dedup", "d", "5"]) == 0
    assert capsys.readouterr().out.strip() == "NEW"
    assert main(["--url", fake_redis_url, "dedup", "d", "5"]) == 2
    assert main(["--url", fake_redis_url, "cas-hash", "h", "f", "a", "b"]) == 3
    main(["--url", fake_redis_url, "HSET", "h", "f", "a"])
    assert main(["--url", fake_redis_url, "cas-hash", "h", "f", "a", "b"]) == 0
    assert main(["--url", fake_redis_url, "cas-hash", "h", "f", "a", "c"]) == 2
    assert main(["--url", fake_redis_url, "emit", "h2", "s2", "status", "ok", "--lookup", "status", "--", "event_type", "pushed", "repo", "g/r", "ref", "main", "sha", "abc", "source", "ship", "initiative", ""]) == 0
    assert main(["--url", fake_redis_url, "counter", "h", "hits", "2"]) == 0
    assert main(["--url", fake_redis_url, "delete", "h", "h2"]) == 0


def test_cli_errors(fake_redis_url, capsys, monkeypatch):
    assert main(["--url", fake_redis_url, "nope"]) == 1
    assert main(["--url", fake_redis_url]) == 1
    assert main(["--url", fake_redis_url, "HGET", "only-one-arg"]) == 1
    monkeypatch.setenv("GITLAB_REDIS_URL", fake_redis_url)
    assert main(["--target", "workflow", "PING"]) == 0
    assert capsys.readouterr().out.strip().endswith("PONG")
    monkeypatch.delenv("BRAIN_REDIS_URL", raising=False)
    with pytest.raises(SystemExit):
        main(["PING"])
    with pytest.raises(SystemExit):
        main(["--bogus", "PING"])
    with pytest.raises(SystemExit):
        main(["--help"])


def test_emit_b64_values(fake_redis_url, capsys):
    import base64
    enc = "b64:" + base64.b64encode(b'{"a": 1}').decode()
    assert main(["--url", fake_redis_url, "emit", "hb", "sb", "payload", enc, "--", "event_type", "test_failed", "repo", "g/r", "detail", enc, "source", "nightly", "initiative", ""]) == 0
    main(["--url", fake_redis_url, "XRANGE", "sb", "-", "+"])
    assert '{"a": 1}' in capsys.readouterr().out
    main(["--url", fake_redis_url, "HGET", "hb", "payload"])
    assert capsys.readouterr().out.strip().splitlines()[-1] == '{"a": 1}'


def test_emit_index(fake_redis_url, capsys):
    assert main(["--url", fake_redis_url, "emit", "initiative:x:meta", "initiative:stream", "status", "planning",
                 "--index", "initiative:_index", "x", "initiative:x:phases", "p1", "--lookup", "status", "--", "event_type", "initiative_planned", "initiative", "x", "total_phases", "3", "source", "initiative-plan"]) == 0
    main(["--url", fake_redis_url, "SMEMBERS", "initiative:_index"])
    assert capsys.readouterr().out.strip().splitlines()[-1] == "x"
    main(["--url", fake_redis_url, "SISMEMBER", "initiative:x:phases", "p1"])
    assert capsys.readouterr().out.strip().splitlines()[-1] == "1"
    main(["--url", fake_redis_url, "HGET", "initiative:x:meta", "status"])
    assert capsys.readouterr().out.strip().splitlines()[-1] == "planning"


def test_cli_scan_and_raw(fake_redis_url, capsys):
    main(["--url", fake_redis_url, "SET", "scan:a", "1"])
    main(["--url", fake_redis_url, "SET", "scan:b", "1"])
    capsys.readouterr()
    assert main(["--raw", "--url", fake_redis_url, "scan", "scan:*"]) == 0
    assert capsys.readouterr().out.splitlines() == ["scan:a", "scan:b"]
    assert main(["--url", fake_redis_url, "scan"]) == 0


def test_counter_by_only(fake_redis_url, capsys):
    assert main(["--url", fake_redis_url, "counter", "n", "3"]) == 0
    assert capsys.readouterr().out.strip() == "3"


def test_render():
    assert render(None) == ""
    assert render(True) == "1"
    assert render({"a": "1"}) == "a\n1"
    assert render(["x", ["y"]]) == "x\ny"
    assert render(3) == "3"


def test_cli_batch(fake_redis_url, capsys, monkeypatch):
    import io
    main(["--url", fake_redis_url, "SET", "b1", "x"])
    capsys.readouterr()
    monkeypatch.setattr("sys.stdin", io.StringIO("EXISTS b1\nGET b1\nGET b-missing\n\nEXISTS b1\n"))
    assert main(["--url", fake_redis_url, "batch"]) == 0
    assert capsys.readouterr().out == "1\nx\n\n1\n"
    monkeypatch.setattr("sys.stdin", io.StringIO("STRLEN b1\nHLEN nohash\n"))
    assert main(["--url", fake_redis_url, "batch"]) == 0
    assert capsys.readouterr().out == "1\n0\n"
    monkeypatch.setattr("sys.stdin", io.StringIO("EVAL x\n"))
    assert main(["--url", fake_redis_url, "batch"]) == 1
