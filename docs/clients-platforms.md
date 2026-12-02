# 客户端与平台配置样例

把 `athsdk[mcp]` 的 MCP 服务接入常见桌面客户端与智能体平台的配置参考。
本篇为**配置级接入**：样例按各平台当期公开文档整理，未逐一实测，以各平台当期文档为准
（n8n 一节已于 2026-12-03 本地端到端实测通过）；
DSH 与九问的实测指南另见 [dsh-integration.md](dsh-integration.md) 与
[jiuwen-integration.md](jiuwen-integration.md)。

## 通用前提

```bash
pip install "athsdk[mcp]"        # 可选增强；不装也不影响主包零依赖

# stdio（桌面客户端 / 本地拉起场景）
python3 -m ath_sdk.mcp_server

# streamable-http（远程平台场景），端点为 http://<host>:9131/mcp
python3 -m ath_sdk.mcp_server --transport streamable-http --port 9131
```

环境变量与 MCP 服务端共用一套（见 README「MCP 服务」章节）：

| 变量 | 作用 |
|---|---|
| `ATH_GATEWAY` | 网关地址 |
| `ATH_CLIENT_ID` / `ATH_CLIENT_SECRET` | 接入方凭证 |
| `ATH_CLIENT_DID` | 接入方 DID |
| `ATH_USER_ID` | 代表的用户标识 |
| `ATH_USER_CONFIRM_SECRET` | 设置后每次授权请求现算确认证明 |
| `ATH_MCP_ALLOWED_PREFIXES` | `ath_request` 放行的路径前缀（逗号分隔） |

> 密钥纪律：下文样例中密钥一律用占位符表示，不落明文；桌面客户端配置文件多为
> 明文 JSON，建议文件权限收紧到 `600`，或经启动脚本从密钥管理注入。

---

## 第一档：桌面客户端与编码助手（stdio 为主）

### Claude Desktop

`claude_desktop_config.json`（设置 → 开发者 → 编辑配置）：

```json
{
  "mcpServers": {
    "ath": {
      "command": "python3",
      "args": ["-m", "ath_sdk.mcp_server"],
      "env": {
        "ATH_GATEWAY": "https://your-gateway.example.com",
        "ATH_CLIENT_ID": "<你的接入方 ID>",
        "ATH_CLIENT_SECRET": "<从密钥管理注入>",
        "ATH_CLIENT_DID": "<你的接入方 DID>",
        "ATH_USER_ID": "<用户标识>",
        "ATH_MCP_ALLOWED_PREFIXES": "/ath/protected/"
      }
    }
  }
}
```

### Claude Code

项目级 `.mcp.json`（随仓库分发时密钥留占位符，由各成员本地注入）：

```json
{
  "mcpServers": {
    "ath": {
      "type": "stdio",
      "command": "python3",
      "args": ["-m", "ath_sdk.mcp_server"],
      "env": {
        "ATH_GATEWAY": "https://your-gateway.example.com",
        "ATH_CLIENT_ID": "<你的接入方 ID>",
        "ATH_CLIENT_SECRET": "<从密钥管理注入>",
        "ATH_CLIENT_DID": "<你的接入方 DID>",
        "ATH_MCP_ALLOWED_PREFIXES": "/ath/protected/"
      }
    }
  }
}
```

或用 CLI（用户级，密钥经 `-e` 传入）：

```bash
claude mcp add ath \
  -e ATH_GATEWAY=https://your-gateway.example.com \
  -e ATH_CLIENT_ID=<你的接入方 ID> \
  -- python3 -m ath_sdk.mcp_server
```

### Cursor

`~/.cursor/mcp.json`（全局）或项目 `.cursor/mcp.json`，结构与 Claude Desktop
的 `mcpServers` 相同（`command` / `args` / `env`）。

### Windsurf

`~/.codeium/windsurf/mcp_config.json`，同样使用 `mcpServers` 结构。

### Zed

`settings.json` 中的 `context_servers`：

```json
{
  "context_servers": {
    "ath": {
      "source": "custom",
      "command": "python3",
      "args": ["-m", "ath_sdk.mcp_server"],
      "env": {
        "ATH_GATEWAY": "https://your-gateway.example.com",
        "ATH_CLIENT_ID": "<你的接入方 ID>",
        "ATH_CLIENT_SECRET": "<从密钥管理注入>",
        "ATH_CLIENT_DID": "<你的接入方 DID>",
        "ATH_MCP_ALLOWED_PREFIXES": "/ath/protected/"
      }
    }
  }
}
```

### Continue

`~/.continue/config.yaml`：

```yaml
mcpServers:
  - name: ath
    command: python3
    args: ["-m", "ath_sdk.mcp_server"]
    env:
      ATH_GATEWAY: https://your-gateway.example.com
      ATH_CLIENT_ID: <你的接入方 ID>
      ATH_CLIENT_SECRET: <从密钥管理注入>
      ATH_CLIENT_DID: <你的接入方 DID>
      ATH_MCP_ALLOWED_PREFIXES: /ath/protected/
```

### ChatGPT

ChatGPT 的 MCP 接入面向**远程服务**（HTTP 传输 + 平台侧认证），需以
streamable-http 起服务并置于公网可达地址，再在平台连接器设置中登记端点；
配置入口与字段以当期官方文档为准。

---

## 第二档：智能体平台（HTTP 为主）

### Dify

需安装插件「MCP SSE / StreamableHTTP」（如 junjiem/mcp_sse）与
「Agent 策略（支持 MCP 工具）」，服务配置为 JSON（Dify 版本建议 1.3+）：

```json
{
  "ath": {
    "transport": "streamable_http",
    "url": "http://<host>:9131/mcp/",
    "headers": {},
    "timeout": 60
  }
}
```

注意：fastmcp 开发的服务 `url` 末尾须带斜杠。

### Coze

通过「MCP 服务（HTTP 类型）」接入：填服务端点 URL 与名称；认证用请求头
`Authorization: Bearer <token>`（coze.cn 平台）。如需在网关侧校验该 Bearer，
可在本服务前挂一层带 Bearer 校验的反向代理。

### 阿里百炼

自定义 MCP 支持三种部署方式：脚本部署（函数计算 FC 托管 stdio npx/uvx）、
AI 网关导入、OpenAPI 导入；也可直接以远程 http 连接已有服务器。Agent 配置
以 MCP 配置 JSON 下发：

```json
{
  "mcpServers": {
    "ath": {
      "type": "http",
      "baseUrl": "http://<host>:9131/mcp",
      "headers": {}
    }
  }
}
```

Responses API 侧支持 SSE 协议 MCP（`server_protocol: "sse"`）。

### 百度千帆 AppBuilder

工作流内置「MCP Server」节点：填请求地址 → 加载 → 工具出现在列表 →
选工具配参数 → 调试。注意：千帆侧返回 `streaming unsupported`，不支持独立
SSE 流，需 Streamable HTTP POST 兼容——本服务的 streamable-http 端点即为此
形态，接入时以实测为准。

### 支付宝 AI 开放平台

官方 MCP 接入指南统一支持千问办公 / Cursor / 百炼 / 自研 Agent；按指南把
本服务的 streamable-http 端点填入对应接入面即可。

### 华为云 AgentArts

自定义接入支持 Stdio（NPX/UVX）与 HTTP（Streamable HTTP / SSE）两种形态，
提供表单或 JSON 编辑（`mcpServers` 结构）；stdio 形态即第一档样例的
`command` / `args` / `env` 三元组。

### n8n

**已实测**（2026-12-03，本地端到端）：n8n 2.49.9（Node ≥ 24）+ MCP Client Tool
节点（v1.4），AI Agent 挂载后由模型真实发起工具调用：`ath_handshake` 五步
（发现→握手→授权→确认→令牌）全绿，`ath_request` 访问 `/ath/protected/ping`
返回接入方 DID，网关审计台账哈希链完整记录全链。

配置要点：

- MCP Client Tool 节点：Endpoint URL 填 `http://<host>:9131/mcp`，Transport
  选 `httpStreamable`，Authentication 选 None——认证由 ATH 协议层完成，
  不走 HTTP 层凭据。
- 节点输出挂到 AI Agent 的 `ai_tool` 口；模型侧用 OpenAI 兼容凭据
  （自定义 Base URL）即可，工具由 MCP 客户端节点自动发现。
- 版本注意：n8n 2.50.x 因上游 `@babel/helper-string-parser@^7.29.17`
  缺版本暂不可安装（2026-12-03 观察），2.49.9 实测可用；n8n 2.x 要求
  Node ≥ 24。
- 环境变量与 MCP 服务端共用一套（见 README「MCP 服务」章节）；
  `ATH_USER_CONFIRM_SECRET` 设置后确认证明由服务端按请求现算，n8n 侧
  无需配置。

---

## 密钥与安全

- 样例中密钥一律占位符；接入方 `client_secret` 只在注册响应中返回一次，
  从密钥管理取用，不进仓库、不进聊天记录。
- HTTP 端点暴露到内网/公网时，前置反向代理做认证与 TLS。
- `ATH_MCP_ALLOWED_PREFIXES` 保持最小放行，只开业务需要的路径前缀。
