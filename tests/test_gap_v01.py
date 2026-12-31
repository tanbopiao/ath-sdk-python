# -*- coding: utf-8 -*-
"""GAP-STACK v0.1 最小核心测试：消息、DID、能力映射、适配桩、探针。"""

import json

import pytest

from ath_sdk.gap import (
    GAP_VERSION,
    PROTO,
    GapError,
    GapMessage,
    NoopA2AAdapter,
    NoopMCPAdapter,
    agent_card_to_registry_entry,
    did_document,
    fingerprint,
    find_capability,
    gap_probe,
    make_response,
    parse_did,
    registry_entry_to_agent_card,
    sign_payload,
    validate_agent_card,
    verify_signature,
)

TS = "2026-12-31T22:00:00+08:00"


def base_envelope(**kw):
    env = {
        "proto": PROTO,
        "version": GAP_VERSION,
        "did": "DID-BR-000002",
        "job_id": "GAP-1234abcd",
        "msg_type": "request",
        "op": "task",
        "layer": "L2",
        "ts": TS,
        "payload": {"job": "demo"},
    }
    env.update(kw)
    return env


# ---------- 消息对象 ----------

def test_message_construct_and_validate():
    msg = GapMessage("DID-BR-000002", "GAP-1234abcd", "request", "task", "L2", TS, {"a": 1})
    assert msg.envelope["proto"] == "GAP/2.0"
    assert validate_envelope_ok(msg.envelope)


def validate_envelope_ok(env):
    from ath_sdk.gap.message import validate_envelope

    return validate_envelope(env) is True


def test_fingerprint_pure_function():
    e1 = base_envelope()
    e2 = base_envelope()
    assert fingerprint(e1) == fingerprint(e2)
    e3 = base_envelope(payload={"job": "changed"})
    assert fingerprint(e1) != fingerprint(e3)
    # sign 字段不参与指纹
    e4 = base_envelope(sign="sha256:whatever")
    assert fingerprint(e1) == fingerprint(e4)


def test_message_rejects_bad_fields():
    with pytest.raises(GapError) as ei:
        GapMessage("DID-BR-000002", "GAP-1234abcd", "request", "no_such_op", "L2", TS)
    assert "op" in ei.value.message
    with pytest.raises(GapError) as ei2:
        GapMessage("DID-BR-000002", "GAP-1234abcd", "request", "task", "L9", TS)
    assert "layer" in ei2.value.message
    with pytest.raises(GapError) as ei3:
        GapMessage("bad-did", "GAP-1234abcd", "request", "task", "L2", TS)
    assert ei3.value.code == 4220


def test_missing_field_raises():
    env = base_envelope()
    del env["ts"]
    from ath_sdk.gap.message import validate_envelope

    with pytest.raises(GapError) as ei:
        validate_envelope(env)
    assert "ts" in ei.value.message


def test_response_envelope():
    req = base_envelope()
    resp = make_response(req, status="ok", code=0, payload={"echo": True})
    assert resp["msg_type"] == "response"
    assert resp["ref"] == req["job_id"]
    assert resp["code"] == 0
    err = make_response(req, status="error", code=4040)
    assert err["status"] == "error" and err["code"] == 4040
    with pytest.raises(GapError):
        make_response(req, status="error", code=9999)
    with pytest.raises(GapError):
        make_response(req, status="ok", code=5)


# ---------- DID ----------

def test_parse_did():
    assert parse_did("DID-BR-000002") == ("BR", "000002")
    with pytest.raises(GapError) as ei:
        parse_did("not-a-did")
    assert ei.value.code == 4010


def test_did_document_deterministic():
    d1 = did_document("DID-BR-000002", capabilities=["task", "query"])
    d2 = did_document("DID-BR-000002", capabilities=["task", "query"])
    assert d1 == d2
    assert d1["alg"] == "HMAC-SHA256"


def test_sign_verify_roundtrip():
    env = base_envelope()
    key = "unit-test-key"
    sig = sign_payload(env, key)
    env["sign"] = sig
    assert verify_signature(env, key) is True
    tampered = dict(env, payload={"job": "tampered"})
    assert verify_signature(tampered, key) is False
    with pytest.raises(GapError):
        verify_signature(base_envelope(), key)  # 缺签名


def test_gap_message_sign_verify():
    msg = GapMessage("DID-BR-000002", "GAP-1234abcd", "request", "task", "L2", TS)
    msg.sign_with("k1")
    assert msg.verify("k1") is True
    assert msg.verify("k2") is False


# ---------- 能力映射 ----------

CARD = {
    "agent_id": "NODE-DEV-DOUBAO-WORK-001",
    "did": "DID-BR-000002",
    "name": "开发工作节点",
    "capabilities": ["job.schedule", "truth.report"],
    "endpoint": "wss://example.internal",
    "ttl": 3600,
    "version": "2.0.0",
}


def test_card_roundtrip():
    entry = agent_card_to_registry_entry(CARD)
    assert entry["node_id"] == CARD["agent_id"]
    assert entry["trust"]["verified"] is False
    card2 = registry_entry_to_agent_card(entry)
    assert card2["agent_id"] == CARD["agent_id"]
    assert card2["capabilities"] == CARD["capabilities"]
    assert validate_agent_card(card2) is True


def test_card_validation_errors():
    bad = dict(CARD, ttl=-1)
    with pytest.raises(GapError):
        validate_agent_card(bad)
    bad2 = dict(CARD, capabilities=["", None])
    with pytest.raises(GapError):
        validate_agent_card(bad2)


def test_find_capability():
    entries = [agent_card_to_registry_entry(CARD)]
    assert find_capability(entries, "truth.report")
    assert not find_capability(entries, "no.such")


# ---------- 适配桩 ----------

def test_noop_adapters():
    a2a = NoopA2AAdapter().card_to_a2a(CARD)
    assert a2a["skills"][0]["id"] == "job-schedule"
    mcp = NoopMCPAdapter().capability_to_tool("truth.report", schema={"type": "object"})
    assert mcp["name"] == "truth_report"
    listing = NoopMCPAdapter().tools_listing(["a.b", "c.d"])
    assert len(listing) == 2


# ---------- 探针与版本口径 ----------

def test_probe_green():
    state, note = gap_probe()
    assert state == "绿"
    assert GAP_VERSION in note


def test_version_via_probe_not_memory():
    """契约第四条：版本以探针实测为准。"""
    state, note = gap_probe()
    assert state == "绿"
    assert "2.0.0" in note


def test_canonical_json_stable():
    from ath_sdk.gap.message import canonical_json

    assert canonical_json({"b": 1, "a": 2}) == '{"a":2,"b":1}'
