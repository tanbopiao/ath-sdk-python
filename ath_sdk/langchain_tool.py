#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ATH SDK —— LangChain 工具集成（可选增强）

把已就绪的 ATHConnector 包装成 LangChain 智能体可直接调用的工具，
让 AI 智能体在可信握手治理下访问受保护资源。

主包保持零依赖：未安装 langchain-core 时，本模块以独立模式工作
（工具逻辑完整可用，只是不能直接挂进 LangChain 智能体）；
安装后（pip install "athsdk[langchain]"）自动成为标准 LangChain 工具。

用法：
    from ath_sdk import connect
    from ath_sdk.langchain_tool import ATHAgentTool

    agent = connect("https://gateway.example.com", client_id=..., client_secret=...)
    tool = ATHAgentTool(connector=agent)
    # 独立调用：tool.invoke({"path": "/ath/protected/ping"})
    # LangChain 智能体：tools = make_ath_tools(agent) 后传入 create_react_agent 等
"""
import json

from .client import ATHConnector, ATHError

__all__ = ["ATHAgentTool", "make_ath_tools"]

_TOOL_NAME = "ath_request"
_TOOL_DESCRIPTION = (
    "通过 ATH 可信握手协议访问网关受保护资源。"
    "输入为 JSON：{\"path\": \"/ath/protected/ping\"}。"
    "仅可访问网关发现文档中列出的受保护端点。"
)

_IMPORT_HINT = (
    "要挂进 LangChain 智能体需安装 langchain-core："
    'pip install "athsdk[langchain]"（或 pip install langchain-core）；'
    "独立调用工具逻辑无需安装。"
)

try:
    from langchain_core.tools import BaseTool
except ImportError:  # pragma: no cover - 依赖缺失时走独立模式
    try:
        from langchain.tools import BaseTool  # 旧版 langchain 兜底
    except ImportError:
        BaseTool = None


class _ATHToolCore:
    """工具核心逻辑：路径校验、鉴权转发、错误回包。与框架无关。

    name/description 不放在本类：pydantic v1 禁止基类属性遮蔽
    同名字段，工具名与描述由各 ATHAgentTool 分支自行声明。
    """

    def __init__(self, connector, allowed_prefixes=("/ath/protected/",)):
        if not hasattr(connector, "protected"):
            raise TypeError("connector 须提供 protected(path) 方法（ATHConnector 或兼容实现）")
        self.connector = connector
        self.allowed_prefixes = tuple(allowed_prefixes)

    def _run(self, query):
        try:
            args = json.loads(query) if isinstance(query, str) else dict(query)
        except (json.JSONDecodeError, TypeError):
            return json.dumps({"error": "输入须为 JSON 对象，含 path 字段"},
                              ensure_ascii=False)
        path = args.get("path", "")
        if not path.startswith("/"):
            return json.dumps({"error": "path 必须以 / 开头"}, ensure_ascii=False)
        if self.allowed_prefixes and not path.startswith(self.allowed_prefixes):
            return json.dumps({
                "error": "path 不在允许范围内，仅可访问：%s"
                         % ", ".join(self.allowed_prefixes),
            }, ensure_ascii=False)
        try:
            resp = self.connector.protected(path)
            return json.dumps(resp, ensure_ascii=False)
        except ATHError as e:
            return json.dumps({"error": str(e), "status": e.status},
                              ensure_ascii=False)

    def invoke(self, query):
        """独立模式下的调用入口；挂进 LangChain 后由框架接管。"""
        return self._run(query)


if BaseTool is not None:
    class ATHAgentTool(_ATHToolCore, BaseTool):
        """LangChain 工具：经 ATH 可信握手访问网关受保护端点。"""

        # pydantic v1（旧 langchain-core）只认带注解的字段声明，
        # 纯类属性 name/description 会被判"field required"；
        # 显式声明为带默认值的字段，pydantic v1/v2 双代兼容。
        name: str = _TOOL_NAME
        description: str = _TOOL_DESCRIPTION
        connector: object
        allowed_prefixes: tuple

        def __init__(self, connector, allowed_prefixes=("/ath/protected/",)):
            # 先做核心校验，再交 pydantic 初始化：字段由 BaseTool 统一接管，
            # 避免在模型未初始化前写属性（pydantic 内部状态缺失会崩）。
            if not hasattr(connector, "protected"):
                raise TypeError(
                    "connector 须提供 protected(path) 方法"
                    "（ATHConnector 或兼容实现）"
                )
            BaseTool.__init__(self, connector=connector,
                              allowed_prefixes=tuple(allowed_prefixes))
else:
    class ATHAgentTool(_ATHToolCore):
        """独立模式工具：逻辑完整可用，挂 LangChain 需安装 langchain-core。"""

        name = _TOOL_NAME
        description = _TOOL_DESCRIPTION

        def __init__(self, connector, allowed_prefixes=("/ath/protected/",)):
            _ATHToolCore.__init__(self, connector, allowed_prefixes)


def make_ath_tools(connector, allowed_prefixes=("/ath/protected/",)):
    """把 ATHConnector 包装为工具列表（已就绪的连接器）。

    allowed_prefixes 限定智能体可访问的路径前缀，默认仅放行
    /ath/protected/ 下的端点，防止智能体越权访问网关管理接口。
    """
    return [ATHAgentTool(connector, allowed_prefixes=allowed_prefixes)]
