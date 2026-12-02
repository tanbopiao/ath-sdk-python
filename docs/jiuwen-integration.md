# 九问（openJiuwen / JiuwenSwarm）接入指南

用 JiuwenSwarm 开源版的 `config.yaml → mcp.servers` 通道把 athsdk 的四个 ATH
工具接入九问智能体。本指南基于 openJiuwen 开源版实测（2026-12）：

- JiuwenSwarm 仓库：github.com/openJiuwen-ai/jiuwenswarm（pip 包名 `workswarm`）
- MCP 客户端实现在 openjiuwen 核心（PyPI `openjiuwen`）：
  `openjiuwen.core.foundation.tool.mcp.client.stdio_client.StdioClient`
- 底层走官方 MCP Python SDK（`ClientSession` + `stdio_client`），与 athsdk
  MCP 服务完全兼容

## 实测结论

用 openjiuwen 0.1.21 的真实 `StdioClient` 代码路径，stdio 拉起
`python -m ath_sdk.mcp_server`，对本地 ATH 网关完成端到端实测（8/8 通过）：

- `McpServerConfig`（`client_type="stdio"`）构建并连接成功
- 工具列表四件齐：`ath_handshake` / `ath_request` / `ath_verify` / `ath_status`
- `ath_handshake` 九步握手到令牌就绪（`ok=true`，含 `hs_id` 与最终 scopes）
- `ath_request` 带令牌访问受保护端点成功
- `ath_status` 令牌缓存可见；客户端密钥与确认密钥全程零回显

## 配置样例

JiuwenSwarm 的 `config/config.yaml`：

```yaml
mcp:
  servers:
    - name: ath
      enabled: true
      transport: stdio
      command: python3
      args: ["-m", "ath_sdk.mcp_server"]
      cwd: /path/to/ath-sdk-python
      env:
        ATH_GATEWAY: https://your-gateway.example.com
        ATH_CLIENT_ID: <你的接入方 ID>
        ATH_CLIENT_SECRET: ${ATH_CLIENT_SECRET}
        ATH_CLIENT_DID: <你的接入方 DID>
        ATH_USER_ID: <用户标识>
        ATH_USER_CONFIRM_SECRET: ${ATH_USER_CONFIRM_SECRET}
        ATH_MCP_ALLOWED_PREFIXES: /ath/protected/
      timeout_s: 60
```

要点：

- `env` 里的 `${VAR}` 占位符由九问的凭据解析器（CredentialStore ∪ 环境变量）
  在运行时替换，配置文件不必落明文密钥。
- `timeout_s` 同时约束连接 initialize 与每次工具调用（缺省 60s）。
- 远程部署可改 `transport: streamable-http` + `url: http://<host>:9131/mcp`，
  服务端先以 `python -m ath_sdk.mcp_server --transport streamable-http
  --port 9131` 起服务。
- Agent 侧用 `/mcp list`、`/mcp reload` 管理连接状态。

## 环境变量

与 MCP 服务端共用一套（见 README「MCP 服务」章节）：`ATH_GATEWAY`、
`ATH_CLIENT_ID`/`ATH_CLIENT_SECRET`、`ATH_CLIENT_DID`、`ATH_USER_ID`、
`ATH_USER_CONFIRM_SECRET`、`ATH_MCP_ALLOWED_PREFIXES`。

## 版本注意

- openjiuwen 核心的 `StdioClient` 依赖官方 MCP SDK；MCP SDK 2.x 起把
  `FastMCP` 改名为 `MCPServer`，athsdk 的 `mcp` 可选依赖已封顶 `mcp<2`。
  在九问环境安装时请保持 `pip install "mcp<2"`（或直接
  `pip install "athsdk[mcp]"` 由依赖上限兜底）。
- JiuwenSwarm 整装依赖较重（含 gitcode 源依赖、chromadb、google-adk 等）；
  本指南的实测走 openjiuwen 核心的真实客户端代码路径，配置契约以
  JiuwenSwarm 官方文档《MCP 服务配置》为准。
