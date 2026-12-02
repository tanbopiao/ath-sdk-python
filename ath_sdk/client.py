#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ATH SDK —— 智能体可信握手客户端（ATH 1.0，纯标准库，零第三方依赖）

一个文件即可拷走使用：本模块不依赖包内其他文件。
九步可信握手：发现 → 注册 → 握手互验 → 授权请求 → 三方交集确认 → 令牌 → 受保护访问 → 吊销。

快速上手：
    from ath_sdk import ATHConnector, connect

    agent = connect(
        gateway="https://api.example.com",       # ATH 网关地址
        client_id="...", client_secret="...", client_did="did:ath:...",
        user_id="user-xxx",
        confirm_credential="...",                # 网关运营方就本次请求签发的确认凭证
    )
    agent.protected("/ath/protected/ping")       # 带令牌访问受保护资源

未注册的智能体先用注册凭证注册（见 register()）；
确认凭证经网关运营方的带外通道（如邮箱）就每次授权请求动态获取。
"""
import hashlib
import hmac
import json
import os
import time
import urllib.error
import urllib.request

__version__ = "0.1.0"

DEFAULT_TIMEOUT = 10


class ATHError(RuntimeError):
    """ATH 流程错误，携带 HTTP 状态码与响应体，便于定位协议偏离点。"""

    def __init__(self, message, status=None, response=None):
        super().__init__(message)
        self.status = status
        self.response = response


class ATHConnector:
    """ATH 1.0 客户端。一个实例对应一个网关接入身份与会话状态。"""

    def __init__(self, gateway, client_id=None, client_secret=None,
                 client_did=None, timeout=DEFAULT_TIMEOUT):
        if not gateway:
            raise ATHError("缺少网关地址：请传入 gateway 或设置环境变量 ATH_GATEWAY")
        self.gateway = gateway.rstrip("/")
        self.client_id = client_id or os.environ.get("ATH_CLIENT_ID", "")
        self.client_secret = client_secret or os.environ.get("ATH_CLIENT_SECRET", "")
        self.client_did = client_did or os.environ.get("ATH_CLIENT_DID", "")
        self.timeout = timeout
        self.hs_id = None
        self.scopes_supported = []
        self.request_id = None
        self.final_scopes = []
        self._token = None
        self._token_exp = 0.0

    # ---- 底层 HTTP ----
    def _request(self, method, path, body=None, headers=None):
        req = urllib.request.Request(
            self.gateway + path,
            json.dumps(body).encode() if body is not None else None,
            headers=headers or {}, method=method)
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as r:
                return r.status, json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            try:
                return e.code, json.loads(e.read().decode("utf-8"))
            except Exception:
                return e.code, {}
        except urllib.error.URLError as e:
            raise ATHError("网络错误: %s" % e.reason)

    def _post(self, path, body=None, headers=None):
        return self._request("POST", path, body, headers)

    def _get(self, path, headers=None):
        return self._request("GET", path, None, headers)

    # ---- 步骤 0：发现 ----
    def discover(self):
        """读取网关发现文档（/.well-known/ath.json），记录支持的权限。"""
        status, doc = self._get("/.well-known/ath.json")
        if status != 200:
            raise ATHError("发现文档不可达", status, doc)
        self.scopes_supported = [s for p in doc.get("supported_providers", [])
                                 for s in p.get("scopes_supported", [])]
        return doc

    # ---- 注册（需网关运营方发放的注册凭证）----
    def register(self, account, registration_credential, scopes=None):
        """用注册凭证注册，取得 client_id / client_secret / DID。

        注册凭证 = HMAC-SHA256(注册密钥, "register:" + 账号名)，只对固定账号名有效，
        由网关运营方发放（演示凭证或邮箱申请）。
        """
        status, resp = self._post("/ath/agents/register", {
            "name": account,
            "registration_proof": registration_credential,
            "scopes": scopes or ["a2a:discover"],
        })
        if status != 200:
            raise ATHError("注册失败", status, resp)
        self.client_id = resp.get("client_id", self.client_id)
        self.client_secret = resp.get("client_secret", self.client_secret)
        self.client_did = resp.get("did", self.client_did)
        return resp

    # ---- 步骤 1-4：握手与身份互验 ----
    def handshake(self):
        """发起握手并完成身份证明（proof = HMAC-SHA256(client_secret, 服务端 nonce)）。"""
        if not (self.client_id and self.client_secret and self.client_did):
            raise ATHError("缺少客户端凭证，请先 register() 或配置 ATH_CLIENT_* 环境变量")
        status, hr = self._post("/ath/handshake/init",
                                {"client_did": self.client_did,
                                 "nonce": os.urandom(16).hex()})
        if status != 200 or hr.get("type") != "handshake_response":
            raise ATHError("握手发起失败", status, hr)
        self.hs_id = hr["hs_id"]
        proof = hmac.new(self.client_secret.encode(), hr["nonce"].encode(),
                         hashlib.sha256).hexdigest()
        status, ir = self._post("/ath/handshake/verify",
                                {"hs_id": self.hs_id, "client_id": self.client_id,
                                 "proof": proof})
        if status != 200 or not ir.get("success"):
            raise ATHError("身份验证未通过", status, ir)
        return ir

    # ---- 步骤 5-6：授权请求 ----
    def request_scopes(self, scopes, user_id):
        """请求权限，返回 request_id。越权项由网关三方交集拦截。"""
        if not self.hs_id:
            raise ATHError("请先完成 handshake()")
        status, ar = self._post("/ath/auth/request",
                                {"hs_id": self.hs_id, "client_id": self.client_id,
                                 "user_id": user_id, "scopes": list(scopes)})
        if status != 200:
            raise ATHError("授权请求失败", status, ar)
        self.request_id = ar["request_id"]
        return self.request_id

    # ---- 步骤 7-8：用户确认（三方权限交集）----
    def confirm(self, approved_scopes, confirm_credential=None):
        """用户侧确认，返回三方交集后的最终权限。

        confirm_credential 为网关运营方就本次请求动态签发的确认凭证
        （HMAC-SHA256(确认密钥, "confirm:" + request_id + ":" + user_id)），
        经邮箱等带外通道获取；网关未启用确认证明校验时可省略。
        """
        if not self.request_id:
            raise ATHError("请先 request_scopes()")
        body = {"request_id": self.request_id, "approved": True,
                "scopes": list(approved_scopes)}
        if confirm_credential:
            body["confirmation_proof"] = confirm_credential
        status, pa = self._post("/ath/auth/confirm", body)
        if status != 200:
            raise ATHError("授权确认失败", status, pa)
        self.final_scopes = pa.get("scope_intersection", {}).get("final", [])
        return self.final_scopes

    # ---- 步骤 9：令牌 ----
    def get_token(self):
        """凭 request_id 换取访问令牌（默认 TTL 3600s，自动缓存）。"""
        if self._token and time.time() < self._token_exp - 30:
            return self._token
        if not self.request_id:
            raise ATHError("请先完成授权确认")
        # P7 对齐: 令牌颁发绑定客户端身份——client_id + 对 request_id 的
        # client_secret 证明, 防止凭泄露的 request_id 截取令牌
        client_proof = hmac.new(self.client_secret.encode(),
                                ("token:" + self.request_id).encode(),
                                hashlib.sha256).hexdigest()
        status, tr = self._post("/ath/token", {"request_id": self.request_id,
                                               "client_id": self.client_id,
                                               "client_proof": client_proof})
        if status != 200 or not tr.get("access_token", "").startswith("ath_"):
            raise ATHError("令牌颁发失败", status, tr)
        self._token = tr["access_token"]
        self._token_exp = time.time() + int(tr.get("expires_in", 3600))
        return self._token

    # ---- 受保护访问与吊销 ----
    def protected(self, path):
        """带令牌访问受保护端点（如 /ath/protected/ping）。"""
        token = self.get_token()
        status, resp = self._get(path, {"Authorization": "Bearer " + token})
        if status != 200:
            raise ATHError("受保护访问失败", status, resp)
        return resp

    def revoke(self):
        """吊销当前令牌，吊销后立即失效。"""
        if not self._token:
            return
        self._post("/ath/token/revoke", {},
                   {"Authorization": "Bearer " + self._token})
        self._token = None
        self._token_exp = 0.0

    # ---- 一步到位 ----
    def ready(self, scopes=("a2a:discover",), user_id="user-default",
              confirm_credential=None):
        """发现 → 握手 → 授权 → 确认 → 令牌，返回自身（已就绪）。"""
        self.discover()
        self.handshake()
        self.request_scopes(scopes, user_id)
        self.confirm(scopes, confirm_credential=confirm_credential)
        self.get_token()
        return self


def connect(gateway, scopes=("a2a:discover",), user_id="user-default",
            client_id=None, client_secret=None, client_did=None,
            confirm_credential=None, timeout=DEFAULT_TIMEOUT):
    """一步到位：创建客户端并完成到令牌为止的全流程，返回已就绪的 ATHConnector。"""
    c = ATHConnector(gateway, client_id=client_id, client_secret=client_secret,
                     client_did=client_did, timeout=timeout)
    return c.ready(scopes=scopes, user_id=user_id,
                   confirm_credential=confirm_credential)
