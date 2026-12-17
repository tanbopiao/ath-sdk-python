---
name: ath-sdk-python
description: 智能体间可信握手（ATH 1.0）客户端：零依赖单文件，易于集成
---

# ATH 客户端 SDK

当需要智能体间可信握手（ATH 1.0）客户端相关能力时使用（智能体治理、智能体安全、权限管控、可信握手）。

## 用法

```bash
pip install ath-sdk-python
# 见 README 快速开始
```

```python
from ath_sdk import ATHConnector

agent = ATHConnector("https://gateway.example.com")
agent.discover()
agent.register("your-account", "<registration-credential>", scopes=["a2a:discover"])
agent.handshake()
agent.protected("/ath/protected/ping")
```

详细接入手册见 `docs/agent-setup.md`。
