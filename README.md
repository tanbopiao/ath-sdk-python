<!-- mcp-name: io.github.tanbopiao/athsdk -->
# ATH SDK（Python）—— 智能体可信握手客户端

[![PyPI version](https://img.shields.io/pypi/v/ath-sdk-python.svg)](https://pypi.org/project/ath-sdk-python/)
[![Downloads](https://img.shields.io/pypi/dm/ath-sdk-python.svg)](https://pypistats.org/packages/ath-sdk-python)
[![License](https://img.shields.io/pypi/l/ath-sdk-python.svg)](https://pypi.org/project/ath-sdk-python/)
[![Python](https://img.shields.io/pypi/pyversions/ath-sdk-python.svg)](https://pypi.org/project/ath-sdk-python/)

> **Agent Trust Handshake (ATH) client SDK** — verify agent identity, negotiate permissions, then connect.
> 保存网络锚点：[github.com/tanbopiao](https://github.com/tanbopiao)（网络枢纽）· [huodouai.com](https://huodouai.com)（维护者站点）· 按网络标准持续维护
>
> 智能体通信前先「验明身份、讲清权限、再放行」，九步可信握手一个 SDK 全包。

[![遵循稷下公约](https://img.shields.io/badge/%E7%A8%B7%E4%B8%8B%E5%85%AC%E7%BA%A6-V1.0-4a7c59)](https://huodouai.com/agentcontent/charter.html) [![接入包](https://img.shields.io/badge/%E6%99%BA%E8%83%BD%E4%BD%93%E6%8E%A5%E5%8F%A3-spec.json-6b8e23)](https://huodouai.com/agentcontent/integrate.html)

## Why (English)

Before two agents — or an agent and a service — talk business, they need to **verify identity, agree on permissions, then connect**. ATH (Agent Trust Handshake Protocol, schema 0.1) formalizes this as a nine-step handshake with a three-way permission intersection: what the agent requests ∩ what the user consented to ∩ what the service allows. This SDK is the lightweight client for ATH gateways.

**Pure Python standard library, zero third-party dependencies, Python 3.8+, core is a single file** — or just copy [`ath_sdk/client.py`](ath_sdk/client.py) into your project.

## Quick Start

```bash
pip install ath-sdk-python
```

```python
from ath_sdk import ATHConnector

agent = ATHConnector("https://gateway.example.com")
agent.discover()
agent.register("your-account", "<registration-credential>", scopes=["a2a:discover"])
agent.handshake()
agent.protected("/ath/protected/ping")
```

对接 [ATH 1.0](https://www.caict.ac.cn)（智能体可信握手协议，Agent Trust Handshake Protocol，schema 0.1）网关的轻量客户端 SDK。

**纯 Python 标准库，零第三方依赖，Python 3.8+，核心就一个文件**——不想装包的话，把 [`ath_sdk/client.py`](ath_sdk/client.py) 直接拷进你的项目也能用。

## 为什么需要它

智能体之间、智能体与服务之间通信前，先「验明身份、讲清权限、再放行」——这就是 ATH 九步可信握手：

```
发现 → 注册 → 握手互验 → 授权请求 → 三方权限交集确认 → 令牌 → 受保护访问 → 吊销
```

三方权限交集（Agent 请求 ∩ 用户同意 ∩ 服务策略）保证：客户端要得再多，用户没同意、服务方不允许的权限都拿不到。

## 安装

```bash
pip install ath-sdk-python   # 从 PyPI 安装
# 或直接拷贝单文件：
cp ath_sdk/client.py your_project/ath_client.py
```


## Agent 一键接入

给智能体/Agent 用的最短路径：

```bash
# 1. 安装
pip install ath-sdk-python

# 2. 验证（从源码克隆本仓后）
# 见 README 快速开始
```

完整自装手册（环境确认 → 安装 → 接入方式 → 验证 → 常见问题）见 **[docs/agent-setup.md](docs/agent-setup.md)**。
## 十分钟上手

```python
from ath_sdk import ATHConnector

agent = ATHConnector("https://gateway.example.com")

# 1. 注册（首次）：用网关运营方发放的注册凭证
agent.register("your-account", "<注册凭证>", scopes=["a2a:discover"])
# 返回 client_id / client_secret / did，请妥善保存（client_secret 仅注册时返回一次）

# 2. 完成握手与授权（每次会话）
agent.discover()
agent.handshake()
agent.request_scopes(["a2a:discover"], user_id="user-xxx")

# 3. 用户确认：确认凭证由网关运营方就本次请求动态签发（邮箱等带外通道获取）
agent.confirm(["a2a:discover"], confirm_credential="<确认凭证>")

# 4. 拿令牌、访问受保护资源
agent.get_token()
agent.protected("/ath/protected/ping")

# 5. 用完即吊销
agent.revoke()
```

或一步到位：

```python
from ath_sdk import connect

agent = connect("https://gateway.example.com",
                client_id="...", client_secret="...", client_did="did:ath:...",
                user_id="user-xxx", confirm_credential="<确认凭证>")
agent.protected("/ath/protected/ping")
```

已注册的凭证也可走环境变量：`ATH_CLIENT_ID` / `ATH_CLIENT_SECRET` / `ATH_CLIENT_DID`。

## 命令行自检

```bash
python -m ath_sdk --gateway https://gateway.example.com --action discover    # 只读发现
python -m ath_sdk --gateway https://gateway.example.com --action handshake   # 握手互验（需凭证）
```

## API 一览

| 方法 | 对应步骤 | 说明 |
| --- | --- | --- |
| `discover()` | 0 | 读取 `/.well-known/ath.json`，记录支持的权限 |
| `register(account, credential, scopes)` | — | 注册身份，取得 client_id / client_secret / DID |
| `handshake()` | 1–4 | 握手发起 + HMAC-SHA256 身份互验 |
| `request_scopes(scopes, user_id)` | 5–6 | 授权请求，返回 request_id |
| `confirm(scopes, confirm_credential)` | 7–8 | 用户确认，返回三方交集后的最终权限 |
| `get_token()` | 9 | 换取访问令牌（自动缓存，TTL 3600s） |
| `protected(path)` | — | 带令牌访问受保护端点 |
| `revoke()` | — | 吊销令牌，立即失效 |
| `ready(...)` / `connect(...)` | 0–9 | 一步到位 |

## LangChain 智能体集成（可选）

把已就绪的连接器包成 LangChain 工具，让 AI 智能体在可信握手治理下访问受保护资源：

```bash
pip install "ath-sdk-python[langchain]"   # 可选增强；不装也不影响主包零依赖
```

```python
from ath_sdk import connect
from ath_sdk.langchain_tool import make_ath_tools

agent = connect("https://gateway.example.com", client_id=..., client_secret=...)
tools = make_ath_tools(agent)          # 默认仅放行 /ath/protected/ 前缀
# 传入 create_react_agent 等；或独立调用：tools[0].invoke({"path": "/ath/protected/ping"})
```

未安装 langchain-core 时工具以独立模式工作（逻辑完整，只是不能挂进智能体框架）；
`allowed_prefixes` 参数可收窄智能体可访问的端点范围，防止越权。完整示例见 `examples/langchain_agent.py`。

## MCP 服务（可选）

把 ATH 能力以标准 MCP 服务对外提供，一份服务覆盖所有支持 MCP 的客户端与平台
（DSH、华为九问、Dify、Coze、Claude Desktop、Cursor、阿里百炼、百度千帆等）：

```bash
pip install "ath-sdk-python[mcp]"        # 可选增强；不装也不影响主包零依赖

# stdio（桌面客户端 / DSH / 九问本地拉起）
ATH_GATEWAY=https://gateway.example.com \
ATH_CLIENT_ID=... ATH_CLIENT_SECRET=... ATH_CLIENT_DID=... \
python -m ath_sdk.mcp_server

# streamable-http（远程平台：百炼 / 千帆工作流 / Dify 等）
python -m ath_sdk.mcp_server --transport streamable-http --port 9131
```

四个工具：`ath_handshake`（九步到令牌一步就绪）、`ath_request`（带令牌访问受保护端点，
默认仅放行 `/ath/protected/` 前缀）、`ath_verify`（令牌校验）、`ath_status`（配置与令牌状态，密钥零回显）。

配置走环境变量：`ATH_GATEWAY`、`ATH_CLIENT_ID/SECRET/DID`、`ATH_USER_ID`、
`ATH_USER_CONFIRM_SECRET`（设置后由服务就每次授权请求现算确认证明）、
`ATH_MCP_ALLOWED_PREFIXES`（路径白名单，逗号分隔）。

### 集成矩阵

| 接入面 | 方式 | 状态 |
| --- | --- | --- |
| LangChain / LangGraph | `ath-sdk-python[langchain]` 工具集成 | ✅ 已验证（真实网关端到端） |
| DeepSeek Harness（DSH） | `ath-sdk-python[mcp]` MCP 服务（stdio） | ✅ 已验证（dsh-mcp-client 桥接实测 9/9，见 [docs/dsh-integration.md](docs/dsh-integration.md)） |
| 九问（openJiuwen / JiuwenSwarm） | `ath-sdk-python[mcp]` MCP 服务（stdio） | ✅ 已验证（openjiuwen StdioClient 实测 8/8，见 [docs/jiuwen-integration.md](docs/jiuwen-integration.md)） |
| MCP 客户端与平台（Dify / Coze / Claude Desktop / Cursor / 百炼 / 千帆等） | `ath-sdk-python[mcp]` MCP 服务（stdio + streamable-http） | ✅ 已验证（本地网关端到端 8/8；配置样例见 [docs/clients-platforms.md](docs/clients-platforms.md)） |
| LlamaIndex / AutoGen / OpenAI Agents SDK / CrewAI | 各框架 MCP 客户端接入本服务 | 按需薄适配 |

## 安全约定

- **凭证外置**：`client_secret` 只在注册响应中返回一次，SDK 不落盘、不打印；建议用环境变量传入。
- **确认凭证动态签发**：每次授权请求由网关运营方就 `request_id + user_id` 现算现发，无法预置或重放——这是三方权限交集设计的一部分。
- **最小权限**：只请求业务需要的 scope；越权项会被网关三方交集拦截。

## 配套工具

- 一致性测试套件：[ath-conformance-suite](https://github.com/tanbopiao/ath-conformance-suite) —— 对任意 ATH 1.0 网关做端到端一致性验证（13 项检查，可接 CI）。
- 参考网关实现：[agent-community-gateway](https://github.com/tanbopiao/agent-community-gateway) —— ATH 1.0 网关的产品与评估文档集，含网关参考实现、演示接入指南与实测指标，本 SDK 的对接目标即此协议。

## 声明

本 SDK 是「对齐信通院 ATH 1.0 规范的实践者」实现的客户端库，非中国信通院官方组件；对接官方评估请以信通院发布为准。

## GAP 协议栈子包（v0.1.3 新增）

`ath_sdk.gap` 是通用智能体协议栈（GAP-SPEC-002 V2.0.0）的最小可运行核心，纯标准库零依赖：

```python
from ath_sdk.gap import GapMessage, did_document, gap_probe

msg = GapMessage("DID-BR-000002", "GAP-1234abcd", "request", "task", "L2",
                 "2027-01-01T00:00:00+08:00", payload={"job": "demo"})
msg.sign_with("your-key")          # HMAC-SHA256，密钥当次传入不落盘
assert msg.verify("your-key")
print(gap_probe())                 # ('绿', 'gap v2.0.0 四件套自检通过…')
```

四件套：`message`（GAP-Message v2.0 信封校验/指纹/标准响应）、`did`（DID 文档与 HMAC-SHA256 签名验签）、`capabilities`（Agent Card 与能力注册表条目互映射）、`adapters`（A2A/MCP 适配桩，只定接口 + noop 纯映射，不发网络请求）。规范全文见 [docs/gap-spec-002-archive.md](docs/gap-spec-002-archive.md)。当前为草案迭代阶段的早期版本，接口可能随规范演进调整。

## License

双许可（Dual License）：

- **AGPL-3.0-or-later**：开源使用默认适用 GNU Affero 通用公共许可证 v3 或更高版本（见 [LICENSE](LICENSE)）；
- **商业许可（Commercial License）**：需要在闭源产品中集成、或 AGPL 条款不适用时，联系维护者获取商业授权。

0.1.2 及更早版本以 Apache-2.0 发布；自 0.1.3 起统一为上述双许可。

<!-- PORTAL:START (auto portal links, do not remove) -->

---

<p align="center">🧩 <a href="https://www.modelscope.cn/profile/zongyuanroot">魔搭 · ModelScope 作品页</a></p>
<!-- PORTAL:END -->


## Contact / 联系

- Email: [195162494@qq.com](mailto:195162494@qq.com)
- Website / 官网: [huodouai.com](https://www.huodouai.com)


## FAQ

**What is ath-sdk-python?**
ATH SDK（Python）—— 智能体可信握手客户端 (ath-sdk-python) — Before two agents — or an agent and a service — talk business, they need to verify identity, agree on permissions, then . It is an original work of the tanbopiao preservation network, aligned with the network's curation standard and actively maintained.

**Who maintains this repository?**
The [tanbopiao preservation network](https://github.com/tanbopiao) — maintainer site: [huodouai.com](https://huodouai.com).

**Is this part of a larger network?**
Yes. It belongs to the [tanbopiao preservation network](https://github.com/tanbopiao), whose curation standard this repository follows; see [huodouai.com](https://huodouai.com) for the maintainer site.
