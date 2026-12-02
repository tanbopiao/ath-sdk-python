# -*- coding: utf-8 -*-
"""MCP 服务模块测试。

不依赖真实网关：用桩连接器验证四个工具的路径校验、JSON 解析、
错误处理与成功路径；mcp 包未安装时验证模块仍可导入（零依赖纪律）。
"""
import json
import os
import unittest

from ath_sdk import ATHError
from ath_sdk.client import ATHConnector


class _StubConnector:
    """最小桩：记录调用并返回固定响应，可注入异常。"""

    def __init__(self, resp=None, err=None):
        self.resp = resp or {"ok": True}
        self.err = err
        self.calls = []
        self.client_id = "client-stub"
        self.client_did = "did:ath:stub"
        self.hs_id = None
        self.request_id = "req-stub"
        self.final_scopes = []
        self._token = None
        self._token_exp = 0.0

    def discover(self):
        self.calls.append("discover")

    def handshake(self):
        self.calls.append("handshake")
        self.hs_id = "hs-stub"

    def request_scopes(self, scopes, user_id):
        self.calls.append(("auth_request", tuple(scopes), user_id))

    def confirm(self, approved_scopes, confirm_credential=None):
        self.calls.append(("confirm", tuple(approved_scopes),
                           confirm_credential))
        self.final_scopes = list(approved_scopes)

    def get_token(self):
        self.calls.append("token")
        import time
        self._token = "ath_stub_token"
        self._token_exp = time.time() + 3600

    def protected(self, path):
        self.calls.append(path)
        if self.err:
            raise self.err
        return self.resp


class TestMCPToolsCore(unittest.TestCase):
    def _tools(self, **kw):
        from ath_sdk.mcp_server import ATHMCPTools
        return ATHMCPTools(connector=kw.pop("connector", _StubConnector()),
                           **kw)

    # ---- ath_handshake ----
    def test_handshake_full_flow(self):
        stub = _StubConnector()
        out = json.loads(self._tools(connector=stub).ath_handshake(
            scopes=["a2a:discover"], user_id="u1"))
        self.assertTrue(out["ok"])
        self.assertTrue(all(out["steps"].values()))
        self.assertEqual(out["hs_id"], "hs-stub")
        self.assertEqual(out["final_scopes"], ["a2a:discover"])
        self.assertIn("token", stub.calls)

    def test_handshake_confirm_credential_computed(self):
        from ath_sdk.mcp_server import ATHMCPTools
        stub = _StubConnector()
        tools = ATHMCPTools(connector=stub, user_confirm_secret="sekrit")
        tools.ath_handshake(scopes=["a2a:discover"], user_id="u1")
        confirm_call = [c for c in stub.calls
                        if isinstance(c, tuple) and c[0] == "confirm"][0]
        self.assertTrue(confirm_call[2])  # 证明已现算注入

    def test_handshake_error_returns_json(self):
        stub = _StubConnector(err=ATHError("握手失败", 403, {}))
        stub.discover = lambda: (_ for _ in ()).throw(
            ATHError("发现文档不可达", 503, {}))
        out = json.loads(self._tools(connector=stub).ath_handshake())
        self.assertFalse(out["ok"])
        self.assertIn("error", out)

    # ---- ath_request ----
    def test_request_success(self):
        stub = _StubConnector(resp={"ping": "pong"})
        out = json.loads(self._tools(connector=stub).ath_request(
            "/ath/protected/ping"))
        self.assertEqual(out, {"ping": "pong"})

    def test_request_rejects_out_of_scope(self):
        out = json.loads(self._tools().ath_request("/admin/keys"))
        self.assertIn("error", out)
        self.assertIn("不在允许范围", out["error"])

    def test_request_rejects_bad_path(self):
        tools = self._tools()
        for bad in ("admin/keys", "", None):
            out = json.loads(tools.ath_request(bad))
            self.assertIn("error", out)

    def test_request_custom_prefixes(self):
        from ath_sdk.mcp_server import ATHMCPTools
        stub = _StubConnector(resp={"ok": 1})
        tools = ATHMCPTools(connector=stub,
                            allowed_prefixes=("/ath/protected/", "/x/"))
        self.assertEqual(json.loads(tools.ath_request("/x/y")), {"ok": 1})
        self.assertIn("error", json.loads(tools.ath_request("/other/z")))

    def test_request_error_passthrough(self):
        stub = _StubConnector(err=ATHError("受保护访问失败", 401, {}))
        out = json.loads(self._tools(connector=stub).ath_request(
            "/ath/protected/ping"))
        self.assertEqual(out["status"], 401)

    # ---- ath_verify ----
    def test_verify_valid_token(self):
        tools = self._tools()
        tools.ath_handshake()  # 桩上直接就绪
        out = json.loads(tools.ath_verify())
        self.assertTrue(out["verified"])

    def test_verify_before_handshake(self):
        out = json.loads(self._tools().ath_verify())
        self.assertFalse(out["verified"])
        self.assertIn("hint", out)

    # ---- ath_status ----
    def test_status_no_secret_leak(self):
        out = json.loads(self._tools().ath_status())
        self.assertTrue(out["client_id_configured"])
        self.assertNotIn("client_secret", json.dumps(out))
        self.assertNotIn("ath_stub", json.dumps(out))

    def test_status_missing_gateway(self):
        from ath_sdk.mcp_server import ATHMCPTools
        old = os.environ.pop("ATH_GATEWAY", None)
        try:
            out = json.loads(ATHMCPTools(connector=None).ath_status())
            self.assertFalse(out["gateway_configured"])
        finally:
            if old is not None:
                os.environ["ATH_GATEWAY"] = old

    # ---- 零依赖纪律 ----
    def test_module_import_without_mcp(self):
        """模块顶层不依赖 mcp 包：未安装时导入与核心逻辑仍可用。"""
        import importlib
        import sys
        saved = {k: v for k, v in sys.modules.items() if k == "mcp"}
        sys.modules["mcp"] = None  # 模拟不可导入
        try:
            mod = importlib.import_module("ath_sdk.mcp_server")
            self.assertIsNotNone(mod.ATHMCPTools)
        finally:
            if saved:
                sys.modules["mcp"] = saved["mcp"]
            else:
                sys.modules.pop("mcp", None)

    def test_build_requires_mcp_hint(self):
        """未安装 mcp 时，构建服务给出可执行的安装提示。"""
        from ath_sdk import mcp_server
        self.assertIn("athsdk[mcp]", mcp_server._IMPORT_HINT)


def _mcp_available():
    try:
        import mcp.server.fastmcp  # noqa: F401
        return True
    except Exception:
        return False


@unittest.skipUnless(_mcp_available(), "mcp 包未安装")
class TestFastMCPServerBuild(unittest.TestCase):
    def test_build_server_has_four_tools(self):
        from ath_sdk.mcp_server import build_mcp_server
        server = build_mcp_server(connector=_StubConnector())
        import asyncio

        async def _list():
            return await server.list_tools()

        tools = asyncio.run(_list())
        names = {t.name for t in tools}
        self.assertEqual(names, {"ath_handshake", "ath_request",
                                 "ath_verify", "ath_status"})


if __name__ == "__main__":
    unittest.main()
