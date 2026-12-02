#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ATH SDK —— MCP 服务模块（可选增强）

把 ATH 可信握手能力以标准 MCP（Model Context Protocol）服务对外提供，
一份服务覆盖所有支持 MCP 的客户端与平台：DSH、华为九问、Dify、Coze、
Claude Desktop、Cursor、阿里百炼、百度千帆等。

主包保持零依赖：本模块顶层不导入 mcp；
构建 MCP 服务实例时才需要安装（pip install "athsdk[mcp]"）。

工具一览：
    ath_handshake  发现 → 握手 → 授权 → 确认 → 令牌，一步就绪
    ath_request    带令牌访问网关受保护端点（默认仅 /ath/protected/ 前缀）
    ath_verify     校验当前会话令牌是否有效
    ath_status     查看接入配置与令牌状态（不回显任何密钥）

配置（环境变量）：
    ATH_GATEWAY              网关地址（必填）
    ATH_CLIENT_ID / ATH_CLIENT_SECRET / ATH_CLIENT_DID   客户端凭证
    ATH_USER_ID              授权主体用户（默认 user-default）
    ATH_USER_CONFIRM_SECRET  用户确认密钥：设置后由本服务就每次授权请求
                             现算确认证明（运营方与接入方同域部署时适用）
    ATH_MCP_ALLOWED_PREFIXES 受保护路径白名单前缀（逗号分隔，默认 /ath/protected/）

运行：
    python -m ath_sdk.mcp_server                        # stdio（桌面客户端）
    python -m ath_sdk.mcp_server --transport streamable-http --port 9131
"""
import hashlib
import hmac
import json
import os
import time

from .client import ATHConnector, ATHError, __version__

__all__ = ["ATHMCPTools", "build_mcp_server", "main"]

_IMPORT_HINT = (
    "构建 MCP 服务需安装官方 MCP Python SDK："
    'pip install "athsdk[mcp]"（或 pip install mcp）；'
    "工具核心逻辑无需安装即可独立测试。"
)

DEFAULT_ALLOWED_PREFIXES = ("/ath/protected/",)


class ATHMCPTools:
    """MCP 四工具的核心逻辑。与框架无关，可独立实例化与测试。

    connector 可注入桩实现（测试）或预配置的 ATHConnector；
    缺省时按环境变量惰性创建。
    """

    def __init__(self, connector=None, allowed_prefixes=None,
                 user_confirm_secret=None):
        self._connector = connector
        prefixes = allowed_prefixes
        if prefixes is None:
            env = os.environ.get("ATH_MCP_ALLOWED_PREFIXES", "")
            prefixes = [p.strip() for p in env.split(",") if p.strip()] \
                if env else None
        self.allowed_prefixes = tuple(prefixes or DEFAULT_ALLOWED_PREFIXES)
        secret = user_confirm_secret
        if secret is None:
            secret = os.environ.get("ATH_USER_CONFIRM_SECRET", "")
        self._confirm_secret = secret.encode() if secret else None

    # ---- 连接器管理 ----
    def _get_connector(self):
        if self._connector is None:
            gateway = os.environ.get("ATH_GATEWAY", "")
            if not gateway:
                raise ATHError("缺少网关地址：请设置 ATH_GATEWAY 环境变量")
            self._connector = ATHConnector(gateway)
        return self._connector

    def _confirm_credential(self, request_id, user_id):
        """就本次授权请求现算确认证明；未配置确认密钥时返回 None。"""
        if not self._confirm_secret:
            return None
        return hmac.new(self._confirm_secret,
                        ("confirm:" + request_id + ":" + user_id).encode(),
                        hashlib.sha256).hexdigest()

    def _run_full_flow(self, scopes, user_id):
        """发现 → 握手 → 授权请求 → 确认 → 令牌。返回 (connector, 明细)。"""
        c = self._get_connector()
        detail = {"discover": False, "handshake": False,
                  "auth_request": False, "confirm": False, "token": False}
        c.discover()
        detail["discover"] = True
        c.handshake()
        detail["handshake"] = True
        c.request_scopes(scopes, user_id)
        detail["auth_request"] = True
        c.confirm(scopes, confirm_credential=self._confirm_credential(
            c.request_id, user_id))
        detail["confirm"] = True
        c.get_token()
        detail["token"] = True
        return c, detail

    # ---- 工具 1：握手就绪 ----
    def ath_handshake(self, scopes=None, user_id=None):
        """执行完整九步流程到令牌就绪。返回 JSON 文本（不含任何密钥）。"""
        scopes = list(scopes) if scopes else ["a2a:discover"]
        user_id = user_id or os.environ.get("ATH_USER_ID", "user-default")
        try:
            c, detail = self._run_full_flow(scopes, user_id)
            return json.dumps({
                "ok": True, "steps": detail,
                "hs_id": c.hs_id,
                "final_scopes": c.final_scopes,
                "expires_in": max(0, int(c._token_exp - time.time())),
            }, ensure_ascii=False)
        except ATHError as e:
            return json.dumps({"ok": False, "error": str(e),
                               "status": e.status}, ensure_ascii=False)

    # ---- 工具 2：受保护请求 ----
    def ath_request(self, path):
        """带令牌访问网关受保护端点。路径须在白名单前缀内。"""
        if not isinstance(path, str) or not path.startswith("/"):
            return json.dumps({"error": "path 必须以 / 开头"},
                              ensure_ascii=False)
        if self.allowed_prefixes and not path.startswith(self.allowed_prefixes):
            return json.dumps({
                "error": "path 不在允许范围内，仅可访问：%s"
                         % ", ".join(self.allowed_prefixes),
            }, ensure_ascii=False)
        try:
            resp = self._get_connector().protected(path)
            return json.dumps(resp, ensure_ascii=False)
        except ATHError as e:
            return json.dumps({"error": str(e), "status": e.status},
                              ensure_ascii=False)

    # ---- 工具 3：令牌校验 ----
    def ath_verify(self):
        """校验当前会话令牌是否有效（本地到期检查，不外发请求）。"""
        try:
            c = self._get_connector()
        except ATHError as e:
            return json.dumps({"verified": False, "error": str(e)},
                              ensure_ascii=False)
        has_token = bool(c._token)
        valid = has_token and time.time() < c._token_exp - 30
        return json.dumps({
            "verified": valid,
            "has_token": has_token,
            "expires_in": max(0, int(c._token_exp - time.time()))
                          if has_token else 0,
            "hint": None if valid else "令牌缺失或已过期，请调用 ath_handshake 重新就绪",
        }, ensure_ascii=False)

    # ---- 工具 4：状态 ----
    def ath_status(self):
        """查看接入配置与状态。只报有无，不回显任何密钥。"""
        gateway = os.environ.get("ATH_GATEWAY", "")
        try:
            c = self._get_connector()
        except ATHError:
            c = None
        has_token = bool(c and c._token)
        return json.dumps({
            "sdk_version": __version__,
            "gateway_configured": bool(gateway),
            "client_id_configured": bool(c and c.client_id),
            "did_configured": bool(c and c.client_did),
            "confirm_secret_configured": bool(self._confirm_secret),
            "token_cached": has_token,
            "token_expires_in": max(0, int(c._token_exp - time.time()))
                                if has_token else 0,
            "allowed_prefixes": list(self.allowed_prefixes),
        }, ensure_ascii=False)


def build_mcp_server(name="athsdk", connector=None, allowed_prefixes=None):
    """构建 FastMCP 服务实例。需要 mcp 包（pip install "athsdk[mcp]"）。"""
    try:
        from mcp.server.fastmcp import FastMCP
    except ImportError as e:
        raise RuntimeError(_IMPORT_HINT) from e

    tools = ATHMCPTools(connector=connector,
                        allowed_prefixes=allowed_prefixes)
    mcp = FastMCP(name)

    @mcp.tool()
    def ath_handshake(scopes: list = None, user_id: str = None) -> str:
        """执行 ATH 九步可信握手到令牌就绪（发现→握手→授权→确认→令牌）。"""
        return tools.ath_handshake(scopes=scopes, user_id=user_id)

    @mcp.tool()
    def ath_request(path: str) -> str:
        """带令牌访问网关受保护端点，如 /ath/protected/ping。"""
        return tools.ath_request(path)

    @mcp.tool()
    def ath_verify() -> str:
        """校验当前 ATH 会话令牌是否有效。"""
        return tools.ath_verify()

    @mcp.tool()
    def ath_status() -> str:
        """查看 ATH 接入配置与令牌状态（不回显密钥）。"""
        return tools.ath_status()

    return mcp


def main(argv=None):
    """命令行入口：python -m ath_sdk.mcp_server [--transport ...] [--port ...]"""
    import argparse
    p = argparse.ArgumentParser(
        prog="python -m ath_sdk.mcp_server",
        description="ATH 可信握手 MCP 服务（stdio / streamable-http）")
    p.add_argument("--transport", choices=["stdio", "streamable-http"],
                   default="stdio", help="传输方式，默认 stdio")
    p.add_argument("--host", default="127.0.0.1",
                   help="streamable-http 监听地址")
    p.add_argument("--port", type=int, default=9131,
                   help="streamable-http 监听端口")
    p.add_argument("--name", default="athsdk", help="MCP 服务名")
    args = p.parse_args(argv)

    if args.transport == "streamable-http":
        server = build_mcp_server(
            name=args.name,
            allowed_prefixes=None)
        server.settings.host = args.host
        server.settings.port = args.port
        server.run(transport="streamable-http")
    else:
        server = build_mcp_server(name=args.name)
        server.run()


if __name__ == "__main__":
    main()
