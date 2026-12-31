# -*- coding: utf-8 -*-
"""GAP-Message v2.0 消息对象（GAP-SPEC-002 第 03 章）。

标准 JSON 固定字段：proto / version / did / job_id / msg_type / op / layer / ts / payload / sign。
校验 + 指纹全为纯函数：同输入同输出，无全局状态、无随机源、无时钟读取。
"""

import hashlib
import json
import re
from datetime import datetime

PROTO = "GAP/2.0"
GAP_VERSION = "2.0.0"

MSG_TYPES = ("request", "response", "event", "heartbeat")

OP_TYPES = (
    "register",
    "deregister",
    "heartbeat",
    "ping",
    "task",
    "result",
    "query",
    "truth_report",
    "fed_join",
    "fed_sync",
)

LAYERS = ("L1", "L2", "L3", "L4", "L5", "L6", "L7")

# 错误码段（规范节选；统一错误语义：报哪个模块、哪个探针、什么现象，不吞异常不静默）
ERROR_CODES = {
    4001: "协议版本不兼容",
    4010: "DID未认证 / 签名无效",
    4030: "权限不足 / 越权",
    4040: "目标能力未注册",
    4080: "任务超时被回收",
    4220: "Schema校验失败",
    5070: "熔断隔离中，请求被拒绝",
}

_TS_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}([+-]\d{2}:\d{2}|Z)$")
_JOB_RE = re.compile(r"^GAP-[0-9a-fA-F-]{8,64}$")
_DID_RE = re.compile(r"^DID-[A-Z0-9]+-\d{4,}$")

_REQUIRED_FIELDS = (
    "proto",
    "version",
    "did",
    "job_id",
    "msg_type",
    "op",
    "layer",
    "ts",
    "payload",
)


class GapError(ValueError):
    """GAP 模块统一错误：携带模块名与现象说明，不吞异常。"""

    def __init__(self, module, code, message):
        self.module = module
        self.code = code
        self.message = message
        super().__init__("[gap/%s] %s: %s" % (module, code, message))


def canonical_json(obj):
    """规范化 JSON：键排序、紧凑分隔符，作为指纹与签名的统一序列化口径。"""
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def fingerprint(envelope):
    """信封指纹：去掉 sign 后对规范化 JSON 取 SHA-256。纯函数，同输入同输出。"""
    body = {k: v for k, v in envelope.items() if k != "sign"}
    digest = hashlib.sha256(canonical_json(body).encode("utf-8")).hexdigest()
    return "sha256:" + digest


def validate_envelope(envelope):
    """校验信封固定字段与取值域；失败抛 GapError（模块 message，码 4220/4001）。"""
    if not isinstance(envelope, dict):
        raise GapError("message", 4220, "信封必须是 JSON 对象")
    for field in _REQUIRED_FIELDS:
        if field not in envelope:
            raise GapError("message", 4220, "缺少固定字段 %s" % field)
    if envelope["proto"] != PROTO:
        raise GapError("message", 4001, "协议标识不兼容：%r" % (envelope["proto"],))
    if envelope["version"] != GAP_VERSION:
        raise GapError("message", 4001, "版本不兼容：%r" % (envelope["version"],))
    if not _DID_RE.match(str(envelope["did"])):
        raise GapError("message", 4220, "DID 格式不合法：%r" % (envelope["did"],))
    if not _JOB_RE.match(str(envelope["job_id"])):
        raise GapError("message", 4220, "工单号格式不合法：%r" % (envelope["job_id"],))
    if envelope["msg_type"] not in MSG_TYPES:
        raise GapError("message", 4220, "msg_type 不在枚举内：%r" % (envelope["msg_type"],))
    if envelope["op"] not in OP_TYPES:
        raise GapError("message", 4220, "op 不在枚举内：%r" % (envelope["op"],))
    if envelope["layer"] not in LAYERS:
        raise GapError("message", 4220, "layer 不在 L1-L7 内：%r" % (envelope["layer"],))
    if not _TS_RE.match(str(envelope["ts"])):
        raise GapError("message", 4220, "时间戳需为 ISO8601 带时区：%r" % (envelope["ts"],))
    if not isinstance(envelope["payload"], dict):
        raise GapError("message", 4220, "payload 必须是对象")
    return True


class GapMessage(object):
    """GAP-Message v2.0 信封。构造即校验；指纹与签名均为纯函数。"""

    def __init__(self, did, job_id, msg_type, op, layer, ts, payload=None, sign=""):
        envelope = {
            "proto": PROTO,
            "version": GAP_VERSION,
            "did": did,
            "job_id": job_id,
            "msg_type": msg_type,
            "op": op,
            "layer": layer,
            "ts": ts,
            "payload": payload if payload is not None else {},
            "sign": sign,
        }
        validate_envelope(envelope)
        self.envelope = envelope

    @property
    def fp(self):
        return fingerprint(self.envelope)

    def sign_with(self, key):
        """按指针制当次用 key 签名（HMAC-SHA256，canonical JSON 口径），key 不落盘。"""
        from .did import sign_payload

        self.envelope["sign"] = sign_payload(self.envelope, key)
        return self.envelope["sign"]

    def verify(self, key):
        from .did import verify_signature

        return verify_signature(self.envelope, key)

    def to_response(self, status="ok", code=0, payload=None):
        return make_response(self.envelope, status=status, code=code, payload=payload)

    def to_dict(self):
        return dict(self.envelope)


def make_response(request_envelope, status="ok", code=0, payload=None):
    """标准响应信封：msg_type=response，ref 关联请求 job_id。"""
    if status not in ("ok", "error"):
        raise GapError("message", 4220, "status 只允许 ok|error")
    if status == "ok" and code != 0:
        raise GapError("message", 4220, "status=ok 时业务码必须为 0")
    if status == "error" and code not in ERROR_CODES:
        raise GapError("message", 4220, "错误码不在规范码段内：%r" % (code,))
    resp = dict(request_envelope)
    resp["msg_type"] = "response"
    resp["status"] = status
    resp["ref"] = request_envelope.get("job_id", "")
    resp["code"] = code
    resp["payload"] = payload if payload is not None else {}
    resp.pop("sign", None)
    return resp


def utc_now_iso():
    """当前时间 ISO8601 带时区。仅由调用方显式调用，不参与指纹纯函数链路。"""
    return datetime.now().astimezone().isoformat(timespec="seconds")
