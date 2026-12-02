# -*- coding: utf-8 -*-
"""ATH SDK —— 智能体可信握手客户端（ATH 1.0）"""
from .client import ATHConnector, ATHError, connect, __version__

__all__ = ["ATHConnector", "ATHError", "connect", "__version__"]


def __getattr__(name):
    # LangChain 集成为可选增强：仅在显式导入时才要求已安装 langchain-core
    if name in ("ATHAgentTool", "make_ath_tools"):
        from . import langchain_tool as _lt
        return getattr(_lt, name)
    raise AttributeError("module %r has no attribute %r" % (__name__, name))
