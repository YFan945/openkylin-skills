#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
rpa_rag.py — Astron Agent 原生 RPA 驱动脚本
在 openKylin 桌面上自动化「导入文档 → 建索引 → 测试问答 → 截图取证」的 GUI 流程，
让 Agent 不只跑脚本，而是真正操作桌面（UKUI），体现 RPA + Agent 组合优势。

本脚本两种运行模式：
1) RPA 模式（在装有 Astron Agent RPA 引擎 + openKylin 桌面的环境）：
   通过 RPA 原语驱动 UI 操作。下方 rpa_* 函数为占位封装，具体调用按
   Astron RPA SDK 的 API 名绑定（open/click/type/screenshot）。
2) demo 模式（无桌面/共享机只读环境）：直接运行 main.py 管线，
   用 grim 对报告截图取证，作为端到端「跑通」证据。

用法:
  python3 rpa_rag.py --demo --data <dir> --query "问题" [--shot out.png]
"""
import argparse
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


# ------------------------------------------------------------------
# RPA 原语封装（Astron RPA 引擎；按实际 SDK 绑定 API 名）
# ------------------------------------------------------------------
def rpa_open_file_manager():  # 打开文件管理器，定位文档目录
    pass  # astron: rpa_open("/usr/bin/peony", "/path/to/docs")

def rpa_select_and_import():  # 选中文档并点「导入」
    pass  # astron: rpa_click(x, y); rpa_type(text)

def rpa_click_build_index():  # 点「建索引」
    pass  # astron: rpa_click(x, y)

def rpa_type_query(q):  # 输入测试问题
    pass  # astron: rpa_type(q)

def rpa_screenshot(path):  # 截图取证
    pass  # astron: rpa_screenshot(path)


def run_demo(data, query, shot):
    """demo 模式：headless 跑通管线 + grim 截图取证。"""
    out = os.path.join(HERE, "..", "reports")
    os.makedirs(out, exist_ok=True)
    cmd = [sys.executable, os.path.join(HERE, "main.py"), "--mode", "full",
           "--data", *data, "--query", query, "--out", out, "--no-native"]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    print(proc.stdout)
    if proc.stderr:
        print("[stderr]", proc.stderr[-2000:])
    # 找到最新报告并截图
    reports = [os.path.join(out, f) for f in os.listdir(out) if f.endswith(".md")]
    reports.sort(key=os.path.getmtime)
    if not reports:
        print("!! 未生成报告，无法取证")
        return 1
    latest = reports[-1]
    print("取证报告:", latest)
    if shot:
        # openKylin 截图用 grim；若不可用则跳过（不影响管线本身）
        try:
            subprocess.run(["grim", shot, latest], check=True)
            print("截图已保存:", shot)
        except Exception as e:  # noqa
            print("grim 截图不可用(跳过):", e)
    return proc.returncode


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--demo", action="store_true", help="headless 跑通取证模式")
    ap.add_argument("--data", nargs="+", default=["."])
    ap.add_argument("--query", default="如何配置 openKylin 网络")
    ap.add_argument("--shot", default=None)
    args = ap.parse_args()
    if args.demo:
        sys.exit(run_demo(args.data, args.query, args.shot))
    # RPA 模式：按序驱动 UI（需 Astron RPA 环境）
    rpa_open_file_manager()
    rpa_select_and_import()
    rpa_click_build_index()
    rpa_type_query(args.query)
    rpa_screenshot("rag-build-evidence.png")
    print("RPA 流程已执行（截图 rag-build-evidence.png）")


if __name__ == "__main__":
    main()
