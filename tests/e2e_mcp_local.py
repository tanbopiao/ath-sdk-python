#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""athsdk MCP 服务端到端实测（本地网关）：
起本地 ATH 网关 → MCP stdio 客户端驱动四工具 →
握手就绪 → 受保护访问 → 越权路径拦截 → 令牌校验与状态。
密钥只在环境变量与本机临时目录流转，不回显。"""
import json
import os
import signal
import subprocess
import sys
import tempfile
import time

REPO = os.environ.get("ATH_SDK_REPO", "./ath-sdk-python")
GW = os.environ.get("ATH_GATEWAY_PATH", "./agent-community-gateway/gateway/ath_gateway.py")
PORT = 9199
BASE = f"http://127.0.0.1:{PORT}"
CONFIRM_SECRET = "e2e-confirm-" + os.urandom(8).hex()

results = []


def say(ok, name, detail=""):
    print(("  PASS " if ok else "  FAIL ") + name + (f"  [{detail}]" if detail else ""))
    results.append(ok)


data_dir = tempfile.mkdtemp(prefix="ath_mcp_e2e_")
env = dict(os.environ,
           ATH_DATA_DIR=data_dir,
           ATH_USER_CONFIRM_SECRET=CONFIRM_SECRET,
           ATH_SEED_DEMO="1")
gw = subprocess.Popen([sys.executable, GW, str(PORT)], env=env,
                      stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
try:
    # 等网关就绪并读取种子接入方凭证
    import urllib.request
    for _ in range(50):
        try:
            urllib.request.urlopen(BASE + "/health", timeout=1)
            break
        except Exception:
            time.sleep(0.2)
    agents = json.load(open(os.path.join(data_dir, "agents.json")))
    cid = next(iter(agents))
    client_env = dict(os.environ,
                      ATH_GATEWAY=BASE,
                      ATH_CLIENT_ID=cid,
                      ATH_CLIENT_SECRET=agents[cid]["client_secret"],
                      ATH_CLIENT_DID=agents[cid]["did"],
                      ATH_USER_ID="user-mcp-e2e",
                      ATH_USER_CONFIRM_SECRET=CONFIRM_SECRET,
                      PYTHONPATH=REPO)

    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client

    params = StdioServerParameters(
        command=sys.executable,
        args=["-m", "ath_sdk.mcp_server"],
        env={k: v for k, v in client_env.items()})

    async def run():
        from mcp import ClientSession
        async with stdio_client(params) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                tools = await session.list_tools()
                names = {t.name for t in tools.tools}
                say(names == {"ath_handshake", "ath_request",
                              "ath_verify", "ath_status"},
                    "工具列表四件齐", ",".join(sorted(names)))

                def unpack(r):
                    return json.loads(r.content[0].text)

                # 1 状态（握手前）
                st = unpack(await session.call_tool("ath_status", {}))
                say(st["gateway_configured"] and not st["token_cached"],
                    "状态：网关已配、令牌未就绪")

                # 2 握手就绪（九步到令牌）
                hs = unpack(await session.call_tool("ath_handshake", {}))
                say(hs.get("ok") and all(hs.get("steps", {}).values()),
                    "握手：九步全流程到令牌",
                    f"scopes={hs.get('final_scopes')}")

                # 3 受保护访问
                rq = unpack(await session.call_tool(
                    "ath_request", {"path": "/ath/protected/ping"}))
                say("error" not in rq, "受保护访问 /ath/protected/ping")

                # 4 越权路径：白名单外
                bad = unpack(await session.call_tool(
                    "ath_request", {"path": "/admin/keys"}))
                say("error" in bad and "不在允许范围" in bad["error"],
                    "越权拦截：白名单外路径被拒")

                # 5 越权 scope：白名单内但令牌无该 scope
                oos = unpack(await session.call_tool(
                    "ath_request", {"path": "/ath/protected/truth:report"}))
                say("error" in oos, "越权拦截：令牌无 truth:report 权限被网关拒",
                    str(oos.get("status")))

                # 6 令牌校验
                vf = unpack(await session.call_tool("ath_verify", {}))
                say(vf.get("verified") is True, "令牌校验：有效")

                # 7 状态（握手后）不泄露密钥
                st2 = unpack(await session.call_tool("ath_status", {}))
                blob = json.dumps(st2)
                say(st2["token_cached"]
                    and agents[cid]["client_secret"] not in blob,
                    "状态：令牌在册且密钥零回显")

    import asyncio
    asyncio.run(run())
finally:
    gw.send_signal(signal.SIGTERM)
    gw.wait(timeout=10)

print("\n%d/%d PASS" % (sum(results), len(results)))
sys.exit(0 if all(results) else 1)
