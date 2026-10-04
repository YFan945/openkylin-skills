#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
probe_channels.py — Linux 桌面自动化的截图 / 注入通道探测
配套技能：linux-capture-injection-probe（openkylin-skills）

用途：在无人值守桌面自动化（含 AstronRPA Python engine）开跑前，探测当前
会话实际可用的截图通道与输入注入通道，输出 JSON 通道矩阵与推荐组合，
避免在 Wayland 上误用只支持 X11 的 scrot/xdotool（AstronRPA engine 的
System.screen_shot 在 Linux 默认走 scrot，Gui.* 键鼠在 Linux 回退 pynput，
二者都依赖 X11；在纯 Wayland 会话会失败）。

退出码：0 至少找到一套可用截图通道；4 无可用截图通道/非 Linux 环境。
零第三方依赖，仅标准库 + 系统命令。

       python3 probe_channels.py --json
       python3 probe_channels.py --probe-live     # 额外真实抓一帧验证协议
"""

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

CAPTURE_CMDS = ["grim", "slurp", "scrot", "xwd", "convert", "import",
                "spectacle", "gnome-screenshot", "gdbus", "dbus-send", "busctl"]
INJECT_CMDS = ["xdotool", "wtype", "ydotool", "dotool", "ydotoold"]
SESSION_CMDS = ["loginctl", "runuser", "python3"]

# /proc/<pid>/comm 中可能出现的合成器/桌面进程
# 注意 comm 最多 15 字符，超长会被内核截断（如 kylin-wlcom-wrapper
# 显示为 kylin-wlcom-wra），检测时同时使用 COMPOSITORS 精确表与
# COMPOSITOR_PREFIXES 前缀规则。
COMPOSITORS = {
    "wlcom": "wlcom (openKylin UKUI, wlroots-based)",
    "kylin-wlcom": "kylin-wlcom (openKylin UKUI, wlroots-based wlcom)",
    "kwin_wayland": "KWin (KDE Plasma)",
    "kwin_wayland_wrapper": "KWin (KDE Plasma)",
    "gnome-shell": "GNOME Shell (Mutter)",
    "sway": "Sway (wlroots)",
    "Hyprland": "Hyprland (wlroots-family)",
    "weston": "Weston (libweston)",
    "wayfire": "Wayfire (wlroots-family)",
    "miracle-wm": "Miracle (wlroots)",
    "labwc": "labwc (wlroots)",
    "river": "River (wlroots)",
    "Xwayland": "XWayland (compatibility bridge, not a compositor)",
}

# comm 前缀 -> (描述, 是否为真正合成器)
# kylin-wlcom-wra 是 wrapper 截断名，不是合成器本体，跳过。
COMPOSITOR_PREFIXES = [
    ("kylin-wlcom-wra", "", False),
    ("kylin-wlcom", "kylin-wlcom (openKylin UKUI, wlroots-based wlcom)", True),
]


def run(cmd, timeout=8):
    try:
        p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                           timeout=timeout, check=False)
        return (p.returncode,
                p.stdout.decode("utf-8", "replace").strip()[:200],
                p.stderr.decode("utf-8", "replace").strip()[:200])
    except FileNotFoundError:
        return 127, "", "not found"
    except subprocess.TimeoutExpired:
        return 124, "", "timeout"
    except OSError as exc:
        return 126, "", str(exc)


def detect_commands(tools):
    found = {}
    bad_markers = ("invalid option", "unknown command", "usage:", "未知命令",
                   "未知的选项")
    for name in tools:
        path = shutil.which(name)
        info = {"available": bool(path), "path": path or ""}
        if path:
            version = ""
            for probe_args in (["--version"], ["-version"], ["-v"], ["-h"]):
                rc, out, err = run([name] + probe_args)
                text = (out or err).splitlines()[0] if (out or err) else ""
                low = text.lower()
                if text and not any(m in low for m in bad_markers):
                    version = text[:120]
                    break
            info["version"] = version
        found[name] = info
    return found


def detect_compositor():
    """遍历 /proc/*/comm 识别合成器进程；非 Linux 返回 unknown。"""
    hits = []
    proc = "/proc"
    if not os.path.isdir(proc):
        return {"detected": [], "hint": "unknown (no /proc)"}
    seen = set()
    for name in os.listdir(proc):
        if not name.isdigit():
            continue
        try:
            with open(os.path.join(proc, name, "comm"), encoding="utf-8",
                      errors="replace") as f:
                comm = f.read().strip()
        except OSError:
            continue
        desc = COMPOSITORS.get(comm, "")
        if not desc:
            for prefix, pdesc, is_compositor in COMPOSITOR_PREFIXES:
                if comm.startswith(prefix):
                    # 命中即停：wrapper 条目 is_compositor=False 时跳过该 comm，
                    # 不能再落到更短的 kylin-wlcom 前缀上。
                    if is_compositor:
                        desc = pdesc
                    break
        if desc and comm not in seen:
            seen.add(comm)
            hits.append({"comm": comm, "description": desc})
    return {"detected": hits,
            "hint": hits[0]["description"] if hits else "undetected"}


def detect_session_env():
    return {
        "XDG_SESSION_TYPE": os.environ.get("XDG_SESSION_TYPE", ""),
        "WAYLAND_DISPLAY": os.environ.get("WAYLAND_DISPLAY", ""),
        "DISPLAY": os.environ.get("DISPLAY", ""),
        "XDG_CURRENT_DESKTOP": os.environ.get("XDG_CURRENT_DESKTOP", ""),
        "XDG_SESSION_DESKTOP": os.environ.get("XDG_SESSION_DESKTOP", ""),
        "XDG_RUNTIME_DIR": os.environ.get("XDG_RUNTIME_DIR", ""),
    }


def detect_uinput():
    info = {"device_exists": os.path.exists("/dev/uinput"), "writable": False}
    if info["device_exists"]:
        info["writable"] = os.access("/dev/uinput", os.W_OK)
    uid = os.environ.get("XDG_RUNTIME_DIR", "/run/user/0")
    sock = os.path.join(uid, ".ydotool_socket")
    info["ydotool_socket"] = sock if os.path.exists(sock) else ""
    return info


def portal_present(gdbus_path):
    """只查询 portal 版本属性，不发起任何截图/授权交互。"""
    if not gdbus_path:
        return False
    rc, out, err = run([
        gdbus_path, "call", "--session",
        "--dest", "org.freedesktop.portal.Desktop",
        "--object-path", "/org/freedesktop/portal/desktop",
        "--method", "org.freedesktop.DBus.Properties.Get",
        "org.freedesktop.portal.ScreenCast", "version",
    ])
    return rc == 0 and "(" in out


def live_grim_test(grim_path):
    """真实抓一帧到临时文件并删除，验证 screencopy 协议当前可用。"""
    fd, path = tempfile.mkstemp(suffix=".png", prefix="probe-grim-")
    os.close(fd)
    os.unlink(path)
    rc, out, err = run([grim_path, "-t", "png", path], timeout=10)
    ok = rc == 0 and os.path.exists(path) and os.path.getsize(path) > 0
    try:
        if os.path.exists(path):
            os.unlink(path)
    except OSError:
        pass
    return {"ok": ok, "detail": err or out}


def recommend(report):
    stype = report["environment"]["XDG_SESSION_TYPE"]
    cmds = report["commands"]["capture"]
    inj = report["commands"]["injection"]
    comps = [h["comm"] for h in report["compositor"]["detected"]]
    wlroots_like = any(c in ("wlcom", "kylin-wlcom", "sway", "Hyprland",
                             "weston", "wayfire", "miracle-wm", "labwc",
                             "river") for c in comps)
    warnings = []
    rec = {"capture": [], "injection": []}

    if stype == "x11" or (not stype and report["environment"]["DISPLAY"]):
        if cmds.get("xwd", {}).get("available") and cmds.get("convert", {}).get("available"):
            rec["capture"].append("xwd+convert")
        if cmds.get("scrot", {}).get("available"):
            rec["capture"].append("scrot")
        if not rec["capture"]:
            warnings.append("X11 会话但未找到 xwd/convert 或 scrot")
        if inj.get("xdotool", {}).get("available"):
            rec["injection"].append("xdotool")
        else:
            warnings.append("X11 会话缺少 xdotool")
    elif stype == "wayland" or report["environment"]["WAYLAND_DISPLAY"]:
        if cmds.get("grim", {}).get("available"):
            rec["capture"].append("grim (wlr-screencopy)")
            if not wlroots_like and not comps:
                warnings.append("已装 grim 但未识别到 wlroots 系合成器；"
                                "KWin/Mutter 不支持 wlr-screencopy，请以 --probe-live 实测为准")
        if report["portal"]["available"]:
            rec["capture"].append("xdg-desktop-portal (可能弹授权框，无人值守需预置允许)")
        if not rec["capture"]:
            warnings.append("Wayland 会话未找到 grim，portal 也不可用")
        if inj.get("wtype", {}).get("available"):
            rec["injection"].append("wtype (virtual-keyboard，需合成器支持)")
        if inj.get("ydotool", {}).get("available"):
            if report["uinput"]["writable"] and report["uinput"]["ydotool_socket"]:
                rec["injection"].append("ydotool (uinput，daemon 与权限就绪)")
            else:
                warnings.append("已装 ydotool，但 /dev/uinput 不可写或 ydotoold 未运行")
                rec["injection"].append("ydotool (需先启动 ydotoold 并配置 uinput 权限)")
        if not rec["injection"]:
            warnings.append("Wayland 会话缺少 wtype/ydotool；pynput/xdotool 在纯 Wayland 全局注入不可用")
    else:
        warnings.append("未识别图形会话（XDG_SESSION_TYPE/DISPLAY/WAYLAND_DISPLAY 均为空）")

    if report["commands"]["capture"].get("scrot", {}).get("available") and (
            stype == "wayland"):
        warnings.append("AstronRPA System.screen_shot 的 Linux 分支调用 scrot，"
                        "纯 Wayland 下会失败：请用本报告推荐的 grim 通道")
    return rec, warnings


def probe(probe_live=False):
    env = detect_session_env()
    capture = detect_commands(CAPTURE_CMDS)
    injection = detect_commands(INJECT_CMDS)
    session_tools = detect_commands(SESSION_CMDS)
    compositor = detect_compositor()
    uinput = detect_uinput()
    portal = {"available": portal_present(capture["gdbus"]["path"])}
    live = {}
    if probe_live and capture["grim"]["available"]:
        live["grim_capture"] = live_grim_test(capture["grim"]["path"])

    report = {
        "schema": "channel-probe/v1",
        "environment": env,
        "compositor": compositor,
        "commands": {"capture": capture, "injection": injection,
                     "session": session_tools},
        "uinput": uinput,
        "portal": portal,
        "live": live,
    }
    rec, warnings = recommend(report)
    report["recommendation"] = rec
    report["warnings"] = warnings
    report["exit_code"] = 0 if rec["capture"] else 4
    return report


def main(probe_live=False, **_kw):
    """模块入口（AstronRPA Script.module 可 import main 调用），返回报告 dict。"""
    return probe(probe_live=bool(probe_live))


def cli_main(argv=None):
    ap = argparse.ArgumentParser(description="Linux 截图/注入通道探测")
    ap.add_argument("--json", action="store_true", help="输出 JSON（默认即 JSON）")
    ap.add_argument("--probe-live", action="store_true",
                    help="在图形会话中真实抓一帧验证 grim 协议可用性")
    args = ap.parse_args(argv)
    report = probe(probe_live=args.probe_live)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    sys.exit(report["exit_code"])


if __name__ == "__main__":
    cli_main()
