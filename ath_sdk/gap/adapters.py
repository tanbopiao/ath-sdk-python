# -*- coding: utf-8 -*-
"""A2A / MCP 适配层桩（GAP-SPEC-002 第 06 章）。

v0.1 只定接口 + noop 实现，不绑平台、不发网络请求。
安全约束（规范原文口径）：对外暴露仅限白名单能力；敏感台账、密钥、内部真值不进公开通道。
"""


class A2AAdapter(object):
    """GAP → A2A 适配接口。capability 映射 skill（'.'→'-'），task 映射 task/submit。"""

    name = "a2a"

    def card_to_a2a(self, card):
        raise NotImplementedError

    def task_to_a2a(self, gap_job):
        raise NotImplementedError


class MCPAdapter(object):
    """GAP → MCP 适配接口。capability 映射 tool {name, schema}。"""

    name = "mcp"

    def capability_to_tool(self, capability, schema=None):
        raise NotImplementedError

    def tools_listing(self, capabilities):
        raise NotImplementedError


class NoopA2AAdapter(A2AAdapter):
    """noop 实现：只做纯映射，不发起任何外部调用。"""

    def card_to_a2a(self, card):
        return {
            "name": card.get("agent_id", ""),
            "skills": [{"id": c.replace(".", "-"), "origin": "gap"} for c in card.get("capabilities", [])],
            "endpoint": card.get("endpoint", ""),
        }

    def task_to_a2a(self, gap_job):
        return {"kind": "task/submit", "ref": gap_job.get("job_id", ""), "payload": gap_job.get("payload", {})}


class NoopMCPAdapter(MCPAdapter):
    """noop 实现：能力名到工具描述的纯映射。"""

    def capability_to_tool(self, capability, schema=None):
        return {"name": capability.replace(".", "_"), "schema": schema or {"type": "object"}}

    def tools_listing(self, capabilities):
        return [self.capability_to_tool(c) for c in capabilities]
