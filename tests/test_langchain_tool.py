# -*- coding: utf-8 -*-
"""LangChain 工具集成测试。

不依赖真实网关：用桩连接器验证工具的路径校验、JSON 解析、
错误处理与成功路径；langchain-core 未安装时验证优雅降级。
"""
import json
import unittest

from ath_sdk import ATHError
from ath_sdk.client import ATHConnector


class _StubConnector:
    """最小桩：只实现 protected()，记录调用并返回固定响应。"""

    def __init__(self, resp=None, err=None):
        self.resp = resp or {"ok": True}
        self.err = err
        self.calls = []

    def protected(self, path):
        self.calls.append(path)
        if self.err:
            raise self.err
        return self.resp


class TestLangChainTool(unittest.TestCase):
    def _tool(self, **kw):
        from ath_sdk.langchain_tool import ATHAgentTool
        return ATHAgentTool(connector=kw.pop("connector", _StubConnector()), **kw)

    def test_success_path(self):
        stub = _StubConnector(resp={"ping": "pong"})
        out = json.loads(self._tool(connector=stub)._run(
            json.dumps({"path": "/ath/protected/ping"})))
        self.assertEqual(out, {"ping": "pong"})
        self.assertEqual(stub.calls, ["/ath/protected/ping"])

    def test_rejects_out_of_scope_path(self):
        out = json.loads(self._tool()._run(json.dumps({"path": "/admin/keys"})))
        self.assertIn("error", out)
        self.assertIn("不在允许范围", out["error"])

    def test_rejects_bad_input(self):
        tool = self._tool()
        for bad in ("not json", json.dumps({"path": "no-slash"}), json.dumps({})):
            out = json.loads(tool._run(bad))
            self.assertIn("error", out)

    def test_ath_error_surfaced(self):
        stub = _StubConnector(err=ATHError("受保护访问失败", 401, {}))
        out = json.loads(self._tool(connector=stub)._run(
            json.dumps({"path": "/ath/protected/ping"})))
        self.assertEqual(out["status"], 401)

    def test_custom_prefixes(self):
        stub = _StubConnector()
        tool = self._tool(connector=stub, allowed_prefixes=("/api/",))
        out = json.loads(tool._run(json.dumps({"path": "/api/data"})))
        self.assertEqual(out, {"ok": True})

    def test_make_ath_tools(self):
        from ath_sdk.langchain_tool import make_ath_tools
        tools = make_ath_tools(_StubConnector())
        self.assertEqual(len(tools), 1)
        self.assertEqual(tools[0].name, "ath_request")

    def test_graceful_without_langchain(self):
        """未装 langchain-core 时：主包导入不受影响，工具以独立模式工作。"""
        import ath_sdk
        try:
            import langchain_core  # noqa: F401
            has_lc = True
        except ImportError:
            has_lc = False
        from ath_sdk.langchain_tool import ATHAgentTool, make_ath_tools
        # 独立模式：逻辑完整可用
        stub = _StubConnector(resp={"ping": "pong"})
        tools = make_ath_tools(stub)
        self.assertEqual(tools[0].invoke({"path": "/ath/protected/ping"}),
                         '{"ping": "pong"}')
        # 主包始终可用
        self.assertTrue(hasattr(ath_sdk, "ATHConnector"))
        self.assertTrue(hasattr(ath_sdk, "ATHAgentTool"))


if __name__ == "__main__":
    unittest.main()
