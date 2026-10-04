#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
lockscreen_match.py — 用 dHash 与基线截图比对，判定当前画面是否为锁屏界面。

配套技能：linux-session-health-check（openkylin-skills）

基线目录约定：
  <baseline-dir>/locked_*.png    锁屏界面基线（一张以上）
  <baseline-dir>/unlocked_*.png  正常桌面基线（一张以上，建议多张）

stdout 输出（单行）：
  LOCKED   d_locked=<int> d_unlocked=<int> std=<float>
  UNLOCKED d_locked=<int> d_unlocked=<int> std=<float>
  UNKNOWN reason=<文本>

退出码：0 UNLOCKED | 1 LOCKED | 4 UNKNOWN
"""

import argparse
import glob
import os
import sys

try:
    from PIL import Image
except ImportError:
    print("UNKNOWN reason=缺少 Pillow（Debian/Ubuntu 请安装 python3-pil）")
    sys.exit(4)

HASH_SIZE = 8  # 8x9 -> 64 bit dHash


def dhash(path, size=HASH_SIZE):
    """差分哈希：相邻像素亮度比较生成 size*size 位整数。"""
    with Image.open(path) as im:
        gray = im.convert("L").resize((size + 1, size), Image.LANCZOS)
        px = gray.tobytes()
    bits = 0
    for row in range(size):
        base = row * (size + 1)
        for col in range(size):
            bits = (bits << 1) | (1 if px[base + col] < px[base + col + 1] else 0)
    return bits


def hamming(a, b):
    return bin(a ^ b).count("1")


def gray_std(path):
    """降采样后的灰度标准差，供人工校准阈值参考。"""
    with Image.open(path) as im:
        small = im.convert("L").resize((32, 32), Image.BILINEAR)
        data = small.tobytes()
    mean = sum(data) / len(data)
    var = sum((v - mean) ** 2 for v in data) / len(data)
    return var ** 0.5


def nearest(path, baselines):
    target = dhash(path)
    best = None
    for ref in baselines:
        try:
            dist = hamming(target, dhash(ref))
        except Exception as exc:  # 个别基线损坏不影响其余基线
            print("WARN: 跳过无法读取的基线 %s: %s" % (ref, exc), file=sys.stderr)
            continue
        if best is None or dist < best:
            best = dist
    return best


def main():
    ap = argparse.ArgumentParser(description="锁屏/桌面画面 dHash 比对")
    ap.add_argument("--shot", required=True, help="待判定截图")
    ap.add_argument("--baselines", required=True, help="基线目录（locked_*.png / unlocked_*.png）")
    ap.add_argument("--max-locked-dist", type=int, default=12,
                    help="判为锁屏时 d_locked 的上限（默认 12，需按环境校准）")
    ap.add_argument("--margin", type=int, default=8,
                    help="d_locked 需比 d_unlocked 至少小多少（默认 8）")
    args = ap.parse_args()

    if not os.path.isfile(args.shot):
        print("UNKNOWN reason=截图不存在: %s" % args.shot)
        return 4

    locked_refs = sorted(glob.glob(os.path.join(args.baselines, "locked_*.png")))
    unlocked_refs = sorted(glob.glob(os.path.join(args.baselines, "unlocked_*.png")))
    if not locked_refs or not unlocked_refs:
        print("UNKNOWN reason=基线不完整（需 locked_*.png 与 unlocked_*.png 各至少一张），目录: %s"
              % args.baselines)
        return 4

    d_locked = nearest(args.shot, locked_refs)
    d_unlocked = nearest(args.shot, unlocked_refs)
    if d_locked is None or d_unlocked is None:
        print("UNKNOWN reason=基线全部无法读取")
        return 4

    std = gray_std(args.shot)
    tail = "d_locked=%d d_unlocked=%d std=%.2f" % (d_locked, d_unlocked, std)

    if d_locked <= args.max_locked_dist and d_locked + args.margin <= d_unlocked:
        print("LOCKED %s" % tail)
        return 1
    if d_unlocked < d_locked:
        print("UNLOCKED %s" % tail)
        return 0
    print("UNKNOWN reason=距离模糊（%s），需人工/多模态复核或重校准阈值" % tail)
    return 4


if __name__ == "__main__":
    sys.exit(main())
