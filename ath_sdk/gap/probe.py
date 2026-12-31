# -*- coding: utf-8 -*-
"""统一健康探针（模块间标准接口契约 V1.0 第一条）：返回三值 绿/黄/红 + 一行说明。

版本口径（契约第四条）：GAP_VERSION 以本模块实测导入为准，不凭记忆。
"""

from . import message as _message
from . import did as _did
from . import capabilities as _caps
from . import adapters as _adapters


def gap_probe():
    """gap 子包自检探针：四件套可导入、常量口径正确即绿。"""
    try:
        checks = [
            _message.PROTO == "GAP/2.0",
            _message.GAP_VERSION == "2.0.0",
            len(_message.OP_TYPES) == 10,
            len(_message.LAYERS) == 7,
            _did.ALG == "HMAC-SHA256",
            callable(_caps.validate_agent_card),
            issubclass(_adapters.NoopA2AAdapter, _adapters.A2AAdapter),
            issubclass(_adapters.NoopMCPAdapter, _adapters.MCPAdapter),
        ]
        if all(checks):
            return ("绿", "gap v%s 四件套自检通过（message/did/capabilities/adapters）" % _message.GAP_VERSION)
        return ("黄", "gap 自检 %d/8 项通过，存在口径漂移" % sum(checks))
    except Exception as exc:  # 统一错误语义：报现象不吞异常
        return ("红", "gap 探针异常：%s" % exc)
