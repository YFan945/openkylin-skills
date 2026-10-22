#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
collect.py — 数据采集
从指定目录 / 文件列表 采集文本类文档（.md/.txt/.py/.conf/.yaml/.html 等）。
可选：预留 OCR 摄入接口（openKylin 端侧文字识别），默认关闭。
"""
import os
import sys

SUPPORTED_EXT = {".md", ".txt", ".py", ".conf", ".cfg", ".ini", ".yaml", ".yml", ".json", ".sh", ".html", ".c", ".cpp", ".h", ".rst", ".log"}


def is_text_file(path):
    ext = os.path.splitext(path)[1].lower()
    return ext in SUPPORTED_EXT


def read_text(path):
    for enc in ("utf-8", "gbk", "latin-1"):
        try:
            with open(path, "r", encoding=enc) as f:
                return f.read()
        except (UnicodeDecodeError, OSError):
            continue
    return ""


def collect(paths):
    """paths: 目录或具体文件路径的列表。返回 [{path, title, text}]"""
    docs = []
    seen = set()
    for p in paths:
        p = os.path.abspath(p)
        if os.path.isfile(p):
            if p in seen:
                continue
            seen.add(p)
            if not is_text_file(p):
                continue
            text = read_text(p)
            if text.strip():
                docs.append({"path": p, "title": os.path.basename(p), "text": text})
        elif os.path.isdir(p):
            for root, _, files in os.walk(p):
                for fn in files:
                    fp = os.path.join(root, fn)
                    if fp in seen:
                        continue
                    if not is_text_file(fp):
                        continue
                    seen.add(fp)
                    text = read_text(fp)
                    if text.strip():
                        docs.append({"path": fp, "title": os.path.relpath(fp, p), "text": text})
    return docs


def ocr_ingest(image_paths):
    """
    可选：openKylin 端侧 OCR 摄入（libkysdk-coreai-vision-dev）。
    当前为骨架：返回每个图片路径的占位，实际接入需在已安装 AI SDK 的环境启用。
    默认不开启，不影响主线跑通。
    """
    return [{"path": ip, "title": os.path.basename(ip), "text": "", "ocr_pending": True} for ip in image_paths]


if __name__ == "__main__":
    docs = collect(sys.argv[1:])
    print(f"采集到 {len(docs)} 份文档")
    for d in docs[:5]:
        print(f"  - {d['title']} ({len(d['text'])} 字符)")
