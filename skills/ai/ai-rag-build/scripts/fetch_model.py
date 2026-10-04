#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
fetch_model.py — 下载本地 ONNX 语义向量模型（BGE-small-zh-v1.5）到技能 models/ 目录。
用途：作为 openKylin AI SDK 原生 embedding 的替代，在 openKylin 上提供
      不依赖 AI 子系统、不上云的真实语义向量(512维)嵌入。
用法：
    python3 fetch_model.py [models_dir] [--mirror hf-mirror.com|huggingface.co]
默认 models_dir = <技能根>/models；仅用 stdlib，零第三方依赖。
"""
import os
import sys
import urllib.request

BASE = "https://hf-mirror.com"
REPO = "Xenova/bge-small-zh-v1.5"
FILES = {
    "model.onnx": "onnx/model.onnx",          # ~95MB, 真实语义向量模型
    "tokenizer.json": "tokenizer.json",        # 词表(WordPiece)
}
CHUNK = 1024 * 256


def download(url, dest):
    if os.path.exists(dest) and os.path.getsize(dest) > 10000:
        print(f"  [skip] {os.path.basename(dest)} 已存在")
        return
    print(f"  [down] {os.path.basename(dest)} <- {url}")
    req = urllib.request.Request(url, headers={"User-Agent": "openkylin-rag-builder"})
    tmp = dest + ".part"
    with urllib.request.urlopen(req, timeout=180) as r, open(tmp, "wb") as f:
        total = 0
        while True:
            chunk = r.read(CHUNK)
            if not chunk:
                break
            f.write(chunk)
            total += len(chunk)
            sys.stdout.write(f"\r     {total // 1024} KB")
            sys.stdout.flush()
    os.replace(tmp, dest)
    print(f"\n  [ok] {os.path.basename(dest)} ({total // 1024} KB)")


def _build_mirror(host):
    """把用户传入的镜像域名归一为完整 URL：
    - 裸域名 hf-mirror.com → https://hf-mirror.com
    - 已带 scheme 的完整 URL 保留
    - 统一去掉末尾 /
    """
    h = (host or BASE).strip()
    if not h.startswith(("http://", "https://")):
        h = "https://" + h
    return h.rstrip("/")


def main():
    # 位置参数第 1 个是 models_dir；--mirror <host> 只消费其值，不当作目录
    positional = [a for a in sys.argv[1:] if not a.startswith("--")]
    root = positional[0] if positional else os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "models")
    mirror = BASE
    if "--mirror" in sys.argv[1:]:
        idx = sys.argv.index("--mirror")
        host = sys.argv[idx + 1] if idx + 1 < len(sys.argv) and not sys.argv[idx + 1].startswith("--") else BASE
        mirror = _build_mirror(host)
    os.makedirs(root, exist_ok=True)
    print(f"目标目录: {root}")
    for local, rel in FILES.items():
        download(f"{mirror}/{REPO}/resolve/main/{rel}", os.path.join(root, local))
    print("完成。若需用该引擎，请确保已安装 onnxruntime：")
    print("    pip3 install onnxruntime   (或 apt install python3-onnxruntime)")


if __name__ == "__main__":
    main()
