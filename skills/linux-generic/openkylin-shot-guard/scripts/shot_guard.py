#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""openKylin 截图守卫 —— 截图不可信，除非被验证过。

在 openKylin / UKUI / Wayland 混合会话下，截图有四种"看起来成功其实失败"的情况，
本工具逐一检测并在失败时给出可执行的下一步，而不是让你自己去发现图片是黑的。

四种失败模式（均来自真实排障经历）：

  1. 黑屏     scrot 是纯 X11 工具，Wayland 会话下产出尺寸正常、纯黑的 PNG
              -> 像素级颜色统计，颜色数过少即判定无效
  2. 不落盘   麒麟截图工具按 PrtSc 后需要手动点「保存」，否则磁盘上什么都没有
              -> wait 模式盯着目标路径 / 监视目录，超时明确提示
  3. 重复图   多次截图被覆盖或另存为同名，MD5 完全一样，实际是同一张图
              -> 记录已产出图的 MD5 指纹，重复即告警
  4. 窄条     区域截图只框到标题栏，输出 1920x80 这类"看起来是图、其实是条"的废图
              -> 检查宽高绝对值和宽高比，异常即拒绝

依赖：仅 Python 标准库。截图后端调用系统的 grim（Wayland 原生）或 scrot（X11）。

用法：
    shot_guard.py check                     诊断本机能不能自动截图
    shot_guard.py snap <输出.png> [延迟]     截一张并自动验证，失败自动换后端
    shot_guard.py wait <输出.png> [超时]     等你手动截图，落盘即验证
    shot_guard.py verify <图片.png> [...]    只校验已有图片，不改文件

退出码：
    0  成功，图片可信
    2  失败（自动截图不可用 / 超时未落盘 / 图片未通过校验）
    1  用法错误
"""
import hashlib
import os
import struct
import subprocess
import sys
import time
import zlib

# ---- 判定阈值（可调，均已在本机实测校准）----
MIN_COLORS = 3            # 低于此颜色数 = 纯色/黑屏
MIN_HEIGHT = 120          # 低于此高度 = 只框到标题栏的窄条
MIN_WIDTH = 200
MAX_ASPECT = 12.0         # 宽高比超过此值 = 疑似横向拼接或窄条
MIN_BYTES = 1024          # 小于 1KB 基本是坏图
EDGE_THRESHOLD = 40       # 相邻像素灰度差超过此值算"边缘"（文字特征）
MULTI_SCREEN_RATIO = 2.2  # 宽高比超过此值判定为多屏拼接

# 手动截图常见的落盘目录（麒麟截图工具默认 ~/桌面 或 ~/Pictures）
WATCH_DIRS = ("~/桌面", "~/Desktop", "~/Pictures", "~/图片", "~/下载", "~/Downloads")
NEW_FILE_GRACE = 90       # wait 模式下，容忍多少秒内的新增文件算"本次截图"


def _expand(p):
    return os.path.expanduser(p)


# ---------------------------------------------------------------- PNG 解码
def decode_rows(path, max_lines=120):
    """只解码 PNG 前若干行提升速度。纯标准库实现，无需 Pillow。

    yield (y, line_bytes, stride, channels)
    """
    with open(path, "rb") as f:
        data = f.read()
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        return
    width, height = struct.unpack(">II", data[16:24])
    color_type = data[25]
    if color_type not in (2, 6):
        return  # 只支持 RGB / RGBA
    channels = 3 if color_type == 2 else 4

    pos = 8
    idat = b""
    while pos < len(data):
        length = struct.unpack(">I", data[pos:pos + 4])[0]
        ctype = data[pos + 4:pos + 8]
        if ctype == b"IDAT":
            idat += data[pos + 8:pos + 8 + length]
        elif ctype == b"IEND":
            break
        pos += 12 + length
        if len(idat) > 8_000_000:
            break
    try:
        raw = zlib.decompress(idat)
    except zlib.error:
        return

    stride = width * channels
    prev = bytearray(stride)
    p = 0
    for y in range(min(max_lines, height)):
        if p >= len(raw):
            return
        filt = raw[p]
        p += 1
        line = bytearray(raw[p:p + stride])
        p += stride
        if len(line) < stride:
            return
        if filt == 1:
            for x in range(channels, stride):
                line[x] = (line[x] + line[x - channels]) & 255
        elif filt == 2:
            for x in range(stride):
                line[x] = (line[x] + prev[x]) & 255
        elif filt == 3:
            for x in range(stride):
                a = line[x - channels] if x >= channels else 0
                line[x] = (line[x] + ((a + prev[x]) >> 1)) & 255
        elif filt == 4:
            for x in range(stride):
                a = line[x - channels] if x >= channels else 0
                b = prev[x]
                c = prev[x - channels] if x >= channels else 0
                pa, pb, pc = abs(b - c), abs(a - c), abs(a + b - 2 * c)
                if pa <= pb and pa <= pc:
                    pr = a
                elif pb <= pc:
                    pr = b
                else:
                    pr = c
                line[x] = (line[x] + pr) & 255
        yield y, line, stride, channels
        prev = line


def png_size(path):
    try:
        with open(path, "rb") as f:
            head = f.read(26)
        if head[:8] != b"\x89PNG\r\n\x1a\n":
            return 0, 0
        return struct.unpack(">II", head[16:24])
    except OSError:
        return 0, 0


def file_md5(path):
    h = hashlib.md5()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def scan(path):
    """一次遍历得到：尺寸、颜色数、左右半屏文字边缘密度。"""
    colors = set()
    left_edge = left_total = right_edge = right_total = 0
    width = height = 0

    for y, line, stride, ch in decode_rows(path):
        if y == 0:
            width = stride // ch
        height = y + 1
        half = stride // 2
        step = max(ch, stride // 400)
        for x in range(0, stride, step):
            colors.add(tuple(line[x:x + 3]))
        for x in range(0, stride - ch, step):
            d = abs(line[x] - line[x + ch]) + abs(line[x + 1] - line[x + 1 + ch])
            if x < half:
                left_total += 1
                if d > EDGE_THRESHOLD:
                    left_edge += 1
            else:
                right_total += 1
                if d > EDGE_THRESHOLD:
                    right_edge += 1

    ld = (left_edge / left_total) if left_total else 0.0
    rd = (right_edge / right_total) if right_total else 0.0
    return width, height, len(colors), ld, rd


# ---------------------------------------------------------------- 校验
def verify(path, seen=None, verbose=True):
    """返回 (是否通过, 原因列表)。seen 为已见 MD5 集合，用于去重。"""
    reasons = []

    if not os.path.exists(path):
        if verbose:
            print("   ❌ 不通过  %s  ——文件不存在" % os.path.basename(path))
            print("        - 截图可能没落盘。麒麟截图工具按 PrtSc 后要手动点「保存」。")
        return False, ["文件不存在"]

    size = os.path.getsize(path)
    if size < MIN_BYTES:
        reasons.append("文件过小（%d 字节 < %d），大概率是坏图" % (size, MIN_BYTES))

    w, h = png_size(path)
    if not w or not h:
        if verbose:
            print("   ❌ 不通过  %s  ——不是有效 PNG 或已损坏" % os.path.basename(path))
        return False, ["不是有效 PNG 或已损坏"]

    if h < MIN_HEIGHT:
        reasons.append("高度只有 %dpx（<%d）——只框到标题栏了，重截时要框住正文" % (h, MIN_HEIGHT))
    if w < MIN_WIDTH:
        reasons.append("宽度只有 %dpx（<%d）" % (w, MIN_WIDTH))
    if h >= MIN_HEIGHT and (w / h) > MAX_ASPECT:
        reasons.append("宽高比 %.1f:1 异常，疑似多屏横向拼接或窄条" % (w / h))

    try:
        _w, _h, ncol, ld, rd = scan(path)
    except Exception as e:
        reasons.append("解码失败: %s" % e)
        ncol = 0
    if ncol < MIN_COLORS:
        reasons.append("颜色数仅 %d（<%d）——纯色/黑屏，%s 在 Wayland 下常出此问题"
                       % (ncol, MIN_COLORS, "scrot"))

    md5 = file_md5(path)
    if seen is not None:
        if md5 in seen:
            reasons.append("MD5 %s 与已存的一张完全相同——这不是新截图，可能是复制/覆盖失败" % md5[:12])
        else:
            seen.add(md5)

    if verbose:
        tag = "✅ 通过" if not reasons else "❌ 不通过"
        info = "%s  %s  %dx%d  %.0fKB  颜色数=%d  md5=%s" % (
            tag, os.path.basename(path), w, h, size / 1024, ncol, md5[:12])
        print("   " + info)
        for r in reasons:
            print("        - " + r)
    return (not reasons), reasons


# ---------------------------------------------------------------- 命令
def cmd_check():
    print("=" * 64)
    print(" 截图环境诊断")
    print("=" * 64)
    print(" [会话变量]")
    for k in ("XDG_SESSION_TYPE", "WAYLAND_DISPLAY", "XDG_RUNTIME_DIR", "DISPLAY"):
        v = os.environ.get(k)
        print("   %-18s = %s" % (k, v if v else "(未设置)"))

    missing = [k for k in ("WAYLAND_DISPLAY", "XDG_RUNTIME_DIR") if not os.environ.get(k)]
    if missing:
        print()
        print("   ⚠️  %s 未设置 —— 这是 Wayland 下截图失败的最常见原因。" % "、".join(missing))
        print("      若在 ssh / 后台终端里跑，先执行：")
        print("        export XDG_RUNTIME_DIR=/run/user/$(id -u)")
        print("        export WAYLAND_DISPLAY=wayland-0")

    print()
    print(" [截图后端]")
    import shutil
    backends = []
    for name in ("grim", "scrot", "kylin-screenshot", "flameshot", "spectacle"):
        p = shutil.which(name)
        print("   %-18s %s" % (name, p or "未安装"))
        if p and name in ("grim", "scrot"):
            backends.append((name, p))

    if not backends:
        print()
        print(" 结论：没有可用的命令行后端，只能用 wait 模式 + 手动截图。")
        return 2

    print()
    print(" [实测]")
    tmp = _expand("~/.shot_guard_probe.png")
    good = []
    for name, _p in backends:
        cmd = ["grim", tmp] if name == "grim" else ["scrot", "-q", "90", tmp]
        try:
            subprocess.run(cmd, timeout=25, check=True,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except Exception as e:
            print("   %-6s 调用失败：%s" % (name, str(e)[:60]))
            continue
        ok, why = verify(tmp, verbose=False)
        _w, _h = png_size(tmp)
        print("   %-6s %dx%d  ->  %s" % (name, _w, _h, "可用" if ok else "无效（" + why[0] + "）"))
        if ok:
            good.append(name)
    try:
        os.remove(tmp)
    except OSError:
        pass

    print()
    print("=" * 64)
    if good:
        print(" 结论：可自动截图，推荐用 %s。" % good[0])
        print("       跑  python3 shot_guard.py snap <路径.png>")
    else:
        print(" 结论：自动截图在当前会话不可用。")
        print("       改用  python3 shot_guard.py wait <路径.png>")
        print("       然后手动截图（PrtSc / Ctrl+Alt+A），它会盯着文件落盘。")
    print("=" * 64)
    return 0 if good else 2


def _pick_region(w, h, half):
    """多屏时决定裁哪一块。half 可为 auto/left/right/full。"""
    try:
        _w, _h, _n, ld, rd = scan(_CUR_OUT)
    except Exception:
        ld = rd = 0
    if half == "left":
        return "0,0 %dx%d" % (w // 2, h)
    if half == "right":
        return "%d,0 %dx%d" % (w // 2, w // 2, h)
    if ld >= rd:
        print("   [i] 双屏拼接 %dx%d —— 左半文字密度 %.3f ≥ 右半 %.3f，取左屏" % (w, h, ld, rd))
        return "0,0 %dx%d" % (w // 2, h)
    print("   [i] 双屏拼接 %dx%d —— 右半文字密度 %.3f > 左半 %.3f，取右屏" % (w, h, ld, rd))
    return "%d,0 %dx%d" % (w // 2, w // 2, h)


_CUR_OUT = ""


def cmd_snap(out, delay=3):
    out = _expand(out)
    global _CUR_OUT
    _CUR_OUT = out
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    import shutil
    seen = set()

    if delay > 0:
        print("   %d 秒后截图，请把目标窗口切到最前..." % delay)
        time.sleep(delay)

    region = os.environ.get("SHOT_REGION", "").strip()
    half = os.environ.get("SHOT_HALF", "auto").strip().lower()

    plan = []
    if shutil.which("grim"):
        plan.append(("grim", ["grim", out]))
    if shutil.which("scrot"):
        plan.append(("scrot", ["scrot", "-q", "90", out]))
    if not plan:
        print("   ❌ 没有可用后端（grim/scrot 都没装）")
        return 2

    for name, cmd in plan:
        try:
            subprocess.run(cmd, timeout=25, check=True,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except Exception:
            print("   [x] %-6s 调用失败" % name)
            continue
        if not (os.path.exists(out) and os.path.getsize(out) > 0):
            print("   [x] %-6s 未产出文件" % name)
            continue

        w, h = png_size(out)
        final_region = None
        if region:
            final_region = region
        elif w and h and (w / h) > MULTI_SCREEN_RATIO and half != "full":
            final_region = _pick_region(w, h, half)

        if final_region and name == "grim":
            try:
                subprocess.run(["grim", "-g", final_region, out], timeout=25, check=True,
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                print("   [i] 已裁剪区域 %s" % final_region)
            except Exception as e:
                print("   [!] 裁剪失败 %s，保留全屏图" % e)

        ok, why = verify(out, seen=seen)
        if ok:
            print("   ✅ 用 %s 成功: %s" % (name, out))
            return 0
        print("   [x] %-6s 产出无效图，换下一个后端" % name)

    print()
    print("   ❌ 自动截图全部失败")
    print("      典型原因：不是图形会话（ssh/tty）、或 WAYLAND_DISPLAY 未导出。")
    print("      请改用:  python3 %s wait %s" % (os.path.basename(__file__), out))
    return 2


def cmd_wait(out, timeout=180):
    """等用户手动截图。先盯目标路径，再盯常用下载目录。"""
    out = _expand(out)
    timeout = max(timeout, 10)
    seen = set()
    t0 = time.time()
    watched = [_expand(d) for d in WATCH_DIRS]
    watched = [d for d in watched if os.path.isdir(d)]

    print("=" * 64)
    print(" 手动截图模式")
    print("=" * 64)
    print(" 请现在手动截图并保存到：")
    print("     %s" % out)
    print()
    print(" 麒麟截图工具注意：按 PrtSc 后必须在弹出的界面里点「保存」，")
    print(" 否则它只留在剪贴板，磁盘上不会出现文件。")
    print()
    print(" 我会盯着下面这些目录的新增 png/jpg：")
    for d in watched:
        print("     %s" % d)
    print()

    baseline = {}
    for d in watched:
        try:
            baseline[d] = {f: os.path.getmtime(os.path.join(d, f))
                           for f in os.listdir(d) if f.lower().endswith((".png", ".jpg", ".jpeg"))}
        except OSError:
            baseline[d] = {}

    last_report = 0
    while time.time() - t0 < timeout:
        if os.path.exists(out) and os.path.getsize(out) > 0:
            print()
            print(" 检测到文件落盘，开始校验：")
            ok, _ = verify(out, seen=seen)
            if ok:
                print("   ✅ 手动截图有效")
                return 0
            print("   ❌ 这张图没通过校验，请重截（原因见上）")
            try:
                os.remove(out)
            except OSError:
                pass

        # 扫监视目录
        for d in watched:
            try:
                now = {f: os.path.getmtime(os.path.join(d, f))
                       for f in os.listdir(d) if f.lower().endswith((".png", ".jpg", ".jpeg"))}
            except OSError:
                continue
            for f, mt in now.items():
                if f not in baseline[d] and mt > t0 - NEW_FILE_GRACE:
                    src = os.path.join(d, f)
                    print()
                    print(" 发现新截图: %s" % src)
                    import shutil as _sh
                    try:
                        _sh.copy2(src, out)
                    except OSError as e:
                        print("   复制失败 %s" % e)
                        continue
                    ok, _ = verify(out, seen=seen)
                    if ok:
                        print("   ✅ 已收录为 %s" % out)
                        return 0
                    print("   ❌ 未通过校验，请重截")

        left = int(timeout - (time.time() - t0))
        if left % 10 == 0 and left != last_report and left > 0:
            last_report = left
            print("   还剩 %d 秒..." % left)
        time.sleep(1)

    print()
    print(" ⏰ 超时 %d 秒，没有检测到有效截图。" % timeout)
    return 2


def cmd_verify(paths):
    print("=" * 64)
    print(" 截图校验")
    print("=" * 64)
    seen = set()
    all_ok = True
    for p in paths:
        ok, _ = verify(_expand(p), seen=seen)
        all_ok &= ok
    print("=" * 64)
    print(" 总计 %d 张，%s" % (len(paths), "全部通过" if all_ok else "存在不合规项（见上）"))
    print("=" * 64)
    return 0 if all_ok else 2


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 1
    cmd = sys.argv[1]

    if cmd == "check":
        return cmd_check()
    if cmd == "snap":
        if len(sys.argv) < 3:
            print("用法: shot_guard.py snap <输出.png> [延迟秒数]")
            return 1
        delay = int(sys.argv[3]) if len(sys.argv) > 3 else 3
        return cmd_snap(sys.argv[2], delay)
    if cmd == "wait":
        if len(sys.argv) < 3:
            print("用法: shot_guard.py wait <输出.png> [超时秒数]")
            return 1
        timeout = int(sys.argv[3]) if len(sys.argv) > 3 else 180
        return cmd_wait(sys.argv[2], timeout)
    if cmd == "verify":
        if len(sys.argv) < 3:
            print("用法: shot_guard.py verify <图片.png> [...]")
            return 1
        return cmd_verify(sys.argv[2:])

    print("未知子命令: %s" % cmd)
    print(__doc__)
    return 1


if __name__ == "__main__":
    sys.exit(main())
