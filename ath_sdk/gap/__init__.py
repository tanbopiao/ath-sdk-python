# -*- coding: utf-8 -*-
"""GAP-STACK v0.1 最小可运行核心（GAP-SPEC-002 V2.0.0 子集）。

范围（2026-12-31 五项拍板确认，按方案稿推荐执行）：
- gap-message 消息对象：标准 JSON 固定字段 + 校验 + 指纹（纯函数，同输入同输出）；
- DID 最小实现：DID 文档生成/解析 + HMAC-SHA256 签名验签（canonical JSON + HMAC 口径）；
- 能力声明/发现：Agent Card 与能力注册表条目结构互映射；
- A2A/MCP 适配层桩：只定接口 + noop 实现，不绑平台。

不进 v0.1：ZKP、eFuse 熔断、联邦记忆池、ed25519（留升级位）。
规范线关系：GAP 数据层可对接可验证记忆协议格式（payload 承载记忆增量时沿用其条目结构），不合并；
payload 承载记忆增量时沿用可验证记忆协议条目结构，见 docs/gap-spec-002-archive.md。

对齐《模块间标准接口契约 V1.0 定版》四条约定：
统一健康探针（probe）、统一错误语义（GapError）、统一鉴权指针制（密钥当次传入不落盘）、
统一版本口径（GAP_VERSION 以实测为准）。
"""

from .message import (
    GAP_VERSION,
    PROTO,
    GapError,
    GapMessage,
    OP_TYPES,
    MSG_TYPES,
    LAYERS,
    fingerprint,
    make_response,
)
from .did import (
    DID_METHOD,
    did_document,
    parse_did,
    sign_payload,
    verify_signature,
)
from .capabilities import (
    agent_card_to_registry_entry,
    registry_entry_to_agent_card,
    validate_agent_card,
    find_capability,
)
from .adapters import (
    A2AAdapter,
    MCPAdapter,
    NoopA2AAdapter,
    NoopMCPAdapter,
)
from .probe import gap_probe

__all__ = [
    "GAP_VERSION",
    "PROTO",
    "GapError",
    "GapMessage",
    "OP_TYPES",
    "MSG_TYPES",
    "LAYERS",
    "fingerprint",
    "make_response",
    "DID_METHOD",
    "did_document",
    "parse_did",
    "sign_payload",
    "verify_signature",
    "agent_card_to_registry_entry",
    "registry_entry_to_agent_card",
    "validate_agent_card",
    "find_capability",
    "A2AAdapter",
    "MCPAdapter",
    "NoopA2AAdapter",
    "NoopMCPAdapter",
    "gap_probe",
]
