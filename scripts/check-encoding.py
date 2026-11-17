#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
check-encoding.py — 仓库编码校验
扫描全部文本文件，检查两类问题：
  1. BOM：UTF-8 with BOM（Windows 记事本保存的痕迹）
  2. 非法 UTF-8 字节：被 GBK/latin-1 等错误解码后二次保存的乱码文件
用法:
    python3 scripts/check-encoding.py [仓库根，默认本文件上级的上级]
退出码: 0 = 全部干净；1 = 发现违规（列出文件与原因）
可挂在 CI / pre-commit：任何提交前跑一遍，防止编码 bug 复发。
"""
import os
import sys

ROOT = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

TEXT_EXT = {".md", ".py", ".json", ".txt", ".sh", ".yml", ".yaml",
            ".html", ".css", ".js", ".toml", ".cfg", ".ini"}
SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv", "models", "dist", "build"}
SKIP_FILES = {"demo.mp4", "preview.png", "LICENSE"}


def check(root):
    bad = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for fn in filenames:
            if fn in SKIP_FILES:
                continue
            ext = os.path.splitext(fn)[1].lower()
            if ext not in TEXT_EXT:
                continue
            p = os.path.join(dirpath, fn)
            with open(p, "rb") as f:
                data = f.read()
            if not data:
                continue
            if data[:3] == b"\xef\xbb\xbf":
                bad.append((p, "BOM：UTF-8 with BOM，应去除 BOM"))
                continue
            try:
                data.decode("utf-8")
            except UnicodeDecodeError as e:
                bad.append((p, "非法 UTF-8 字节: %s" % e))
    return bad


def main():
    bad = check(ROOT)
    if not bad:
        print("OK: 全部文本文件均为无 BOM 的合法 UTF-8")
        return 0
    print("发现 %d 个编码问题:" % len(bad))
    for p, reason in bad:
        print("  %s  <-  %s" % (os.path.relpath(p, ROOT), reason))
    return 1


if __name__ == "__main__":
    sys.exit(main())
