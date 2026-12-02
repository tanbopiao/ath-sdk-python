#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""命令行自检：python -m ath_sdk --gateway https://api.example.com"""
import argparse
import json
import os
import sys

from .client import ATHConnector, ATHError


def main():
    ap = argparse.ArgumentParser(description="ATH 1.0 客户端自检")
    ap.add_argument("--gateway", default=os.environ.get("ATH_GATEWAY", ""),
                    help="ATH 网关地址（或环境变量 ATH_GATEWAY）")
    ap.add_argument("--action", choices=["discover", "handshake"], default="discover",
                    help="discover=只读发现文档；handshake=发现+握手互验（需凭证）")
    args = ap.parse_args()
    if not args.gateway:
        sys.exit("请通过 --gateway 或环境变量 ATH_GATEWAY 指定网关地址")
    try:
        c = ATHConnector(args.gateway)
        doc = c.discover()
        if args.action == "discover":
            print(json.dumps(doc, ensure_ascii=False, indent=2))
            return
        c.handshake()
        print("握手互验通过")
    except ATHError as e:
        sys.exit("自检失败: %s (status=%s)" % (e, e.status))


if __name__ == "__main__":
    main()
