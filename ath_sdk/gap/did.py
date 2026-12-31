# -*- coding: utf-8 -*-
"""DID 最小实现（GAP-SPEC-002 第 07 章确权子集）。

- DID 文档生成 / 解析；
- HMAC-SHA256 签名验签（canonical JSON + HMAC 口径）；
- 鉴权指针制：密钥只由调用方当次传入，本模块不存、不落盘、不入档。
- ed25519 留升级位：ALG 常量已预留，v0.1 不引第三方依赖。
"""

import hashlib
import hmac
import json
import re

from .message import GapError, canonical_json

DID_METHOD = "DID-BR"
DID_RE = re.compile(r"^DID-([A-Z0-9]+)-(\d{4,})$")
ALG = "HMAC-SHA256"
ALG_UPGRADE = "ed25519"  # 升级位：候依赖决策，v0.1 不启用


def parse_did(did):
    """解析 DID，返回 (method, id_number)；不合法抛 GapError(4010)。"""
    m = DID_RE.match(str(did))
    if not m:
        raise GapError("did", 4010, "DID 格式不合法：%r" % (did,))
    return m.group(1), m.group(2)


def did_document(did, capabilities=None, endpoint="", version="2.0.0"):
    """生成 DID 文档（确定性：同输入同输出，无时间戳字段）。"""
    method, number = parse_did(did)
    return {
        "did": "DID-%s-%s" % (method, number),
        "method": DID_METHOD,
        "alg": ALG,
        "capabilities": list(capabilities or []),
        "endpoint": endpoint,
        "version": version,
    }


def sign_payload(payload, key):
    """对任意可 JSON 化载荷做 HMAC-SHA256 签名，返回 'sha256:<hex>'。

    签名口径：canonical_json（键排序紧凑序列化）后 HMAC，与信封指纹同构。
    """
    if isinstance(key, str):
        key = key.encode("utf-8")
    body = payload if not isinstance(payload, dict) else {k: v for k, v in payload.items() if k != "sign"}
    digest = hmac.new(key, canonical_json(body).encode("utf-8"), hashlib.sha256).hexdigest()
    return "sha256:" + digest


def verify_signature(payload, key, sign=None):
    """验签：恒时比较，不泄露差异位置。sign 缺省从 payload['sign'] 取。"""
    if sign is None:
        sign = payload.get("sign", "") if isinstance(payload, dict) else ""
    if not sign:
        raise GapError("did", 4010, "缺少签名，无法验签")
    expected = sign_payload(payload, key)
    return hmac.compare_digest(expected, sign)


def did_from_json(doc_text):
    """从 JSON 文本解析 DID 文档；失败抛 GapError(4220)。"""
    try:
        doc = json.loads(doc_text)
    except (TypeError, ValueError) as exc:
        raise GapError("did", 4220, "DID 文档非合法 JSON：%s" % exc)
    if not isinstance(doc, dict) or "did" not in doc:
        raise GapError("did", 4220, "DID 文档缺少 did 字段")
    parse_did(doc["did"])
    return doc
