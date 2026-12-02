#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""十分钟上手示例：发现 → 注册 → 握手 → 授权请求。

说明：用户确认环节需要网关运营方就本次请求动态签发的确认凭证
（邮箱等带外通道获取），拿到后填入命令行第二个参数即可走完全流程。
用法：python3 quickstart.py <网关地址> [确认凭证]
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from ath_sdk import ATHConnector, ATHError  # noqa: E402

GATEWAY = sys.argv[1] if len(sys.argv) > 1 else "https://api.huodouai.com"
CONFIRM_CREDENTIAL = sys.argv[2] if len(sys.argv) > 2 else None
# 演示网关内置只读演示凭证（仅对固定账号名有效，可随时被运营方轮换）：
DEMO_ACCOUNT = "caict-eval-demo"
DEMO_CREDENTIAL = "8bc722ea2faf0f7533eb5fbc2dda1efaad8d2c3d959a4c41037dd33c3237c3a4"

agent = ATHConnector(GATEWAY)

doc = agent.discover()
print("[1] 发现文档 OK，协议版本:", doc.get("ath_version"))

reg = agent.register(DEMO_ACCOUNT, DEMO_CREDENTIAL, scopes=["a2a:discover"])
print("[2] 注册 OK，DID:", reg.get("did"))
print("    （client_secret 仅本次返回，生产环境请妥善保存）")

agent.handshake()
print("[3] 握手互验 OK")

request_id = agent.request_scopes(["a2a:discover"], user_id="user-quickstart")
print("[4] 授权请求 OK，request_id:", request_id[:16] + "...")

if CONFIRM_CREDENTIAL:
    agent.confirm(["a2a:discover"], confirm_credential=CONFIRM_CREDENTIAL)
    print("[5] 三方交集确认 OK，最终权限:", agent.final_scopes)
    agent.get_token()
    print("[6] 令牌已取得:", agent.get_token()[:12] + "...")
    print("    受保护探针:", agent.protected("/ath/protected/ping"))
    agent.revoke()
    print("[7] 令牌已吊销")
else:
    print("[5] 待确认：将 request_id 与 user_id 发给网关运营方获取确认凭证后，")
    print("    调 agent.confirm(['a2a:discover'], confirm_credential=...) 继续全流程。")
