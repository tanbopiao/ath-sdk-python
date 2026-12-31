# -*- coding: utf-8 -*-
"""能力声明/发现：GAP Agent Card 与能力注册表条目结构互映射（GAP-SPEC-002 第 04 章 L3）。"""

from .message import GapError

CARD_FIELDS = ("agent_id", "did", "name", "capabilities", "endpoint", "ttl", "version")


def validate_agent_card(card):
    """校验 Agent Card 必备字段与类型；失败抛 GapError(4220)。"""
    if not isinstance(card, dict):
        raise GapError("capabilities", 4220, "Agent Card 必须是对象")
    for field in CARD_FIELDS:
        if field not in card:
            raise GapError("capabilities", 4220, "Agent Card 缺少字段 %s" % field)
    if not isinstance(card["capabilities"], list) or not all(
        isinstance(c, str) and c for c in card["capabilities"]
    ):
        raise GapError("capabilities", 4220, "capabilities 必须是非空字符串列表")
    if not isinstance(card["ttl"], int) or card["ttl"] <= 0:
        raise GapError("capabilities", 4220, "ttl 必须为正整数秒")
    return True


def agent_card_to_registry_entry(card):
    """Agent Card → 能力注册表条目（统一能力注册表：能力/负载/信任三条件派单口径）。"""
    validate_agent_card(card)
    return {
        "node_id": card["agent_id"],
        "did": card["did"],
        "display_name": card["name"],
        "capabilities": sorted(set(card["capabilities"])),
        "endpoint": card["endpoint"],
        "ttl_seconds": card["ttl"],
        "protocol_version": card["version"],
        "trust": {"source": "agent_card", "verified": False},
    }


def registry_entry_to_agent_card(entry):
    """能力注册表条目 → Agent Card（发现侧反向映射）。"""
    if not isinstance(entry, dict):
        raise GapError("capabilities", 4220, "注册表条目必须是对象")
    for field in ("node_id", "did", "capabilities"):
        if field not in entry:
            raise GapError("capabilities", 4220, "注册表条目缺少字段 %s" % field)
    return {
        "agent_id": entry["node_id"],
        "did": entry["did"],
        "name": entry.get("display_name", entry["node_id"]),
        "capabilities": list(entry["capabilities"]),
        "endpoint": entry.get("endpoint", ""),
        "ttl": entry.get("ttl_seconds", 3600),
        "version": entry.get("protocol_version", "2.0.0"),
    }


def find_capability(entries, capability):
    """按能力名检索（规范 query 语义）：返回含该能力的条目列表。"""
    return [e for e in entries if isinstance(e, dict) and capability in (e.get("capabilities") or [])]
