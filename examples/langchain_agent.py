#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""LangChain 智能体接入示例：让 AI 智能体经可信握手访问受保护资源。

前置：pip install "athsdk[langchain]"
运行：ATH_GATEWAY=... ATH_CLIENT_ID=... ATH_CLIENT_SECRET=... ATH_CLIENT_DID=... \
     python examples/langchain_agent.py
"""
import json
import os

from ath_sdk import ATHConnector
from ath_sdk.langchain_tool import make_ath_tools


def main():
    connector = ATHConnector(
        gateway=os.environ["ATH_GATEWAY"],
        client_id=os.environ.get("ATH_CLIENT_ID"),
        client_secret=os.environ.get("ATH_CLIENT_SECRET"),
        client_did=os.environ.get("ATH_CLIENT_DID"),
    ).ready(scopes=("a2a:discover",))

    tools = make_ath_tools(connector)
    tool = tools[0]

    # 单独调用：智能体视角的一次受保护访问
    result = tool.invoke({"path": "/ath/protected/ping"})
    print("受保护访问结果：", result)

    # 交给 LangChain 智能体：tools 可直接传入 create_react_agent 等
    print("已生成工具：", [t.name for t in tools])
    print("工具描述：", tool.description)


if __name__ == "__main__":
    main()
