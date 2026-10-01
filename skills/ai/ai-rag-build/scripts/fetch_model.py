#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
fetch_model.py 鈥?涓嬭浇鏈湴 ONNX 璇箟鍚戦噺妯″瀷锛圔GE-small-zh-v1.5锛夊埌鎶€鑳?models/ 鐩綍銆?鐢ㄩ€旓細浣滀负 openKylin AI SDK 鍘熺敓 embedding 鐨勬浛浠ｏ紝鍦?openKylin 涓婃彁渚?      涓嶄緷璧?AI 瀛愮郴缁熴€佷笉涓婁簯鐨勭湡瀹炶涔夊悜閲?512缁?宓屽叆銆?鐢ㄦ硶锛?    python3 fetch_model.py [models_dir] [--mirror hf-mirror.com|huggingface.co]
榛樿 models_dir = <鎶€鑳芥牴>/models锛涗粎鐢?stdlib锛岄浂绗笁鏂逛緷璧栥€?"""
import os
import sys
import urllib.request

BASE = "https://hf-mirror.com"
REPO = "Xenova/bge-small-zh-v1.5"
FILES = {
    "model.onnx": "onnx/model.onnx",          # ~95MB, 鐪熷疄璇箟鍚戦噺妯″瀷
    "tokenizer.json": "tokenizer.json",        # 璇嶈〃(WordPiece)
}
CHUNK = 1024 * 256


def download(url, dest):
    if os.path.exists(dest) and os.path.getsize(dest) > 10000:
        print(f"  [skip] {os.path.basename(dest)} 宸插瓨鍦?)
        return
    print(f"  [down] {os.path.basename(dest)} <- {url}")
    req = urllib.request.Request(url, headers={"User-Agent": "ai-rag-build"})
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


def main():
    root = sys.argv[1] if len(sys.argv) > 1 else os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "models")
    mirror = BASE
    for a in sys.argv[1:]:
        if a.startswith("--mirror"):
            idx = sys.argv.index(a)
            host = sys.argv[idx + 1] if idx + 1 < len(sys.argv) else BASE
            mirror = "https://" + host.lstrip("https://").rstrip("/")
    os.makedirs(root, exist_ok=True)
    print(f"鐩爣鐩綍: {root}")
    for local, rel in FILES.items():
        download(f"{mirror}/{REPO}/resolve/main/{rel}", os.path.join(root, local))
    print("瀹屾垚銆傝嫢闇€鐢ㄨ寮曟搸锛岃纭繚宸插畨瑁?onnxruntime锛?)
    print("    pip3 install onnxruntime   (鎴?apt install python3-onnxruntime)")


if __name__ == "__main__":
    main()
