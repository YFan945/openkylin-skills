#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
session_guard.py — Linux 无人值守桌面会话健康前置检查
配套技能：linux-session-health-check（openkylin-skills）

两种使用形态：

1. 命令行（Agent 按 SKILL.md 调用）：
       python3 session_guard.py --json
       python3 session_guard.py --recover
       python3 session_guard.py --lock-mode dhash --baseline-dir /path/baselines

2. AstronRPA「Script.module 运行 Python 模块」原子：
       from session_guard import main
       result = main(recover=True, lock_mode="agent")
   模块入口 main(**kwargs) 返回结构化 dict（契约：可导入模块 + main 函数）。

默认只读：仅查询 logind 属性与截图。写操作（loginctl activate /
unlock-session）必须显式传 recover=True / unlock=True。

锁屏判定：
  lock_mode="agent"（默认）
      脚本只负责确认会话活性并保留截图，verdict=NEEDS_VISUAL，
      退出码 4（未完成视觉确认前门禁不放行）。调用方（多模态 Agent，
      或 RPA 的 CV.is_image_exist 原子）读取 shot 路径的图片完成判读。
  lock_mode="dhash"
      调用可选旁路 references/lockscreen_match.py（需 python3-pil 与基线图），
      输出 LOCKED/UNLOCKED。

退出码：0 HEALTHY | 1 LOCKED | 2 INACTIVE | 3 RECOVERED | 4 UNKNOWN/NEEDS_VISUAL/ERROR
"""

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time

EXIT_HEALTHY = 0
EXIT_LOCKED = 1
EXIT_INACTIVE = 2
EXIT_RECOVERED = 3
EXIT_UNKNOWN = 4

SESSION_ID_RE = re.compile(r"^[A-Za-z0-9_-]+$")
GRAPHICAL_TYPES = ("wayland", "x11")

# 向 SKILL 编排层暴露的稳定键
_RESULT_KEYS = (
    "verdict", "exit_code", "session", "name", "type", "class", "state",
    "active", "locked_hint", "remote", "seat", "recovered", "lock_mode",
    "shot", "d_locked", "d_unlocked", "std", "note",
)


def _run(cmd, env=None, timeout=30):
    """以列表参数执行命令，返回 (rc, stdout_text, stderr_text)，不使用 shell。"""
    try:
        p = subprocess.run(
            cmd, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            timeout=timeout, check=False,
        )
        return (
            p.returncode,
            p.stdout.decode("utf-8", "replace").strip(),
            p.stderr.decode("utf-8", "replace").strip(),
        )
    except FileNotFoundError:
        return 127, "", "command not found: %s" % cmd[0]
    except subprocess.TimeoutExpired:
        return 124, "", "timeout: %s" % " ".join(cmd)
    except OSError as exc:
        return 126, "", str(exc)


def _have(cmd):
    return shutil.which(cmd) is not None


def _new_result(note=""):
    r = {k: "" for k in _RESULT_KEYS}
    r["exit_code"] = EXIT_UNKNOWN
    r["recovered"] = False
    r["lock_mode"] = "agent"
    r["note"] = note
    return r


def _show_session(sid, props):
    # 注意：短选项必须写成 "-p" "Name" 两个 argv 元素；写成 "-p=Name" 会被
    # getopt 当成名为 "=Name" 的属性而静默返回空（真机实测）。
    argv = ["loginctl", "show-session", str(sid)]
    for p in props:
        argv += ["-p", p]
    rc, out, err = _run(argv)
    if rc != 0:
        return None, err or "loginctl show-session failed"
    vals = {}
    for line in out.splitlines():
        if "=" in line:
            k, v = line.split("=", 1)
            vals[k] = v
    return vals, ""


def _list_sessions():
    rc, out, _ = _run(["loginctl", "list-sessions", "--no-legend"])
    sids = []
    if rc == 0:
        for line in out.splitlines():
            sid = line.split()[0] if line.split() else ""
            if sid:
                sids.append(sid)
    return sids


def resolve_session(session_id="", target_user=""):
    """返回 (sid, error)。优先显式指定，其次 self，再次枚举唯一图形会话。"""
    if session_id:
        if not SESSION_ID_RE.match(str(session_id)):
            return "", "非法会话 ID: %r" % session_id
        vals, err = _show_session(session_id, ["Id"])
        if vals is None:
            return "", "会话不存在: %s（%s）" % (session_id, err)
        return str(session_id), ""

    vals, _ = _show_session("self", ["Id", "Type"])
    if vals and vals.get("Type") in GRAPHICAL_TYPES and vals.get("Id"):
        return vals["Id"], ""

    candidates = []
    for sid in _list_sessions():
        p, err = _show_session(sid, ["Type", "Class", "Seat", "Remote", "Name"])
        if p is None:
            continue
        if p.get("Type") not in GRAPHICAL_TYPES:
            continue
        if p.get("Class") != "user" or not p.get("Seat"):
            continue
        if p.get("Remote") != "no":
            continue
        if target_user and p.get("Name") != target_user:
            continue
        candidates.append((sid, p.get("Name", "")))

    if not candidates:
        return "", "未发现带 seat 的本地图形用户会话（可显式指定 session 或 user）"
    if len(candidates) > 1:
        return "", "发现多个图形会话 %s，请显式指定 session" % ",".join(
            s for s, _ in candidates)
    return candidates[0][0], ""


def _session_env(leader, key):
    """从会话 leader 进程 /proc/<pid>/environ 读取环境变量（需同用户或 root）。"""
    if not leader or not leader.isdigit():
        return ""
    path = "/proc/%s/environ" % leader
    try:
        with open(path, "rb") as f:
            for item in f.read().split(b"\0"):
                if item.startswith(key.encode() + b"="):
                    return item.split(b"=", 1)[1].decode("utf-8", "replace")
    except OSError:
        return ""
    return ""


def _capture(result, leader, evidence_dir, keep_shot=False):
    """按会话类型截图，成功返回路径，失败时把 result 置 UNKNOWN 并返回 None。"""
    stype = result["type"]
    user = result["name"]
    os.makedirs(evidence_dir, exist_ok=True)
    try:
        os.chmod(evidence_dir, 0o777)
    except OSError:
        pass

    seq = int(result.get("_seq") or 0) + 1
    result["_seq"] = seq
    shot = os.path.join(evidence_dir, "shot-%d.png" % seq)

    run_as = []
    try:
        target_uid = subprocess.run(
            ["id", "-u", user], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
        ).stdout.decode().strip() if user else ""
        if target_uid and str(os.geteuid()) != target_uid and str(os.geteuid()) != "0":
            result["note"] = "跨用户截图需以 root 运行（当前用户与会话属主 %s 不同）" % user
            return None
        if target_uid and str(os.geteuid()) == "0":
            if not _have("runuser"):
                result["note"] = "跨用户截图需要 runuser（util-linux）"
                return None
            run_as = ["runuser", "-u", user, "--"]
    except (AttributeError, OSError):
        # 非 POSIX 平台（如开发机 Windows 烟测）无 os.geteuid / id 命令
        pass

    if stype == "wayland":
        if not _have("grim"):
            result["note"] = "Wayland 截图需要 grim（wlroots 系 screencopy 协议）"
            return None
        rt = os.environ.get("XDG_RUNTIME_DIR") or _session_env(leader, "XDG_RUNTIME_DIR")
        wd = os.environ.get("WAYLAND_DISPLAY") or _session_env(leader, "WAYLAND_DISPLAY")
        if not rt or not wd:
            result["note"] = "无法确定 XDG_RUNTIME_DIR/WAYLAND_DISPLAY，请在目标会话环境运行"
            return None
        env = dict(os.environ)
        env["XDG_RUNTIME_DIR"] = rt
        env["WAYLAND_DISPLAY"] = wd
        rc, _, err = _run(run_as + ["grim", "-t", "png", shot], env=env)
        if rc != 0:
            result["note"] = ("grim 截图失败（合成器不支持 screencopy/锁屏期禁止抓屏/"
                              "环境变量不正确），不能据此推断锁屏：%s" % err)
            return None
    elif stype == "x11":
        if not _have("xwd") or not _have("convert"):
            result["note"] = "X11 截图需要 xwd（x11-apps）与 ImageMagick convert"
            return None
        disp = os.environ.get("DISPLAY") or _session_env(leader, "DISPLAY")
        if not disp:
            result["note"] = "无法确定 DISPLAY，请在目标会话环境运行"
            return None
        env = dict(os.environ)
        env["DISPLAY"] = disp
        try:
            with open(shot, "wb") as out_f:
                p1 = subprocess.Popen(
                    run_as + ["xwd", "-root", "-silent", "-display", disp],
                    stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, env=env)
                p2 = subprocess.Popen(
                    ["convert", "xwd:-", shot],
                    stdin=p1.stdout, stdout=subprocess.DEVNULL,
                    stderr=subprocess.PIPE, env=env)
                if p1.stdout:
                    p1.stdout.close()
                p2.communicate(timeout=30)
                p1.wait(timeout=30)
                rc = p2.returncode
        except (OSError, subprocess.TimeoutExpired) as exc:
            rc, err = 1, str(exc)
        else:
            err = ""
        if rc != 0:
            result["note"] = "xwd/convert 截图失败（X 授权/环境变量不正确）：%s" % err
            return None
    else:
        result["note"] = "不支持的会话类型 Type=%s（仅支持 wayland/x11）" % stype
        return None

    if not os.path.exists(shot) or os.path.getsize(shot) == 0:
        result["note"] = "截图文件为空"
        return None
    if not keep_shot:
        result["_cleanup_shot"] = shot
    result["shot"] = shot
    return shot


def _activate(sid, timeout=10):
    rc, _, err = _run(["loginctl", "activate", str(sid)])
    if rc != 0:
        return False, "loginctl activate 失败：通常需要 root 或 polkit 授权" \
                      "（org.freedesktop.login1.manage）%s" % err
    for _ in range(max(1, int(timeout))):
        v, _ = _show_session(sid, ["Active"])
        if v and v.get("Active") == "yes":
            return True, ""
        time.sleep(1)
    return False, "activate 后等待 %ss 仍为 Active=no" % timeout


def _dhash_detect(shot, baseline_dir, max_locked_dist=12, margin=8, script_dir=None):
    """调用可选 dHash 旁路。返回 (label, detail_dict, error)。"""
    helper = os.path.join(script_dir or os.path.dirname(__file__),
                          "..", "references", "lockscreen_match.py")
    helper = os.path.abspath(helper)
    if not os.path.exists(helper):
        return "UNKNOWN", {}, "dHash 旁路脚本不存在: %s" % helper
    rc, out, err = _run([
        sys.executable, helper, "--shot", shot, "--baselines", baseline_dir,
        "--max-locked-dist", str(max_locked_dist), "--margin", str(margin),
    ])
    detail = {}
    for token in out.split():
        if "=" in token:
            k, v = token.split("=", 1)
            if k in ("d_locked", "d_unlocked", "std"):
                detail[k] = v
    label = out.split()[0] if out else "UNKNOWN"
    if label not in ("LOCKED", "UNLOCKED"):
        return "UNKNOWN", detail, err or out
    return label, detail, ""


def _cleanup_artifacts(result):
    """dhash 模式（keep_shot=False）下清理截图与自建的临时证据目录，
    避免全屏画面（可能含用户名/SSID/通知片段）在 /tmp 残留。"""
    shot = result.get("_cleanup_shot")
    if shot:
        try:
            os.unlink(shot)
        except OSError:
            pass
    d = result.get("_cleanup_dir")
    if d:
        shutil.rmtree(d, ignore_errors=True)


def main(session="", user="", recover=False, unlock=False,
         lock_mode="agent", json_output=False, baseline_dir="",
         max_locked_dist=12, margin=8, activate_timeout=10,
         evidence_dir="", keep_shot=False, **_extra):
    """核心入口：既可 CLI 调用，也可被 AstronRPA Script.module 原子 import 调用。

    负责创建 result，并在返回后统一清理运行期截图/临时证据目录（dhash 模式）。
    """
    result = _new_result()
    try:
        return _guard(result, session, user, recover, unlock, lock_mode,
                      json_output, baseline_dir, max_locked_dist, margin,
                      activate_timeout, evidence_dir, keep_shot, **_extra)
    finally:
        _cleanup_artifacts(result)


def _guard(result, session="", user="", recover=False, unlock=False,
           lock_mode="agent", json_output=False, baseline_dir="",
           max_locked_dist=12, margin=8, activate_timeout=10,
           evidence_dir="", keep_shot=False, **_extra):
    """检查流程主体：就地填充并返回 result（由 main 负责创建与清理）。"""
    result["lock_mode"] = lock_mode

    if not _have("loginctl"):
        result["note"] = "未找到 loginctl：本技能仅适用于带 systemd-logind 的 Linux"
        result["verdict"] = "UNKNOWN"
        return result

    sid, err = resolve_session(str(session or ""), str(user or ""))
    if not sid:
        result["verdict"] = "UNKNOWN"
        result["note"] = err
        return result

    props = ("Id", "Name", "Type", "Class", "State", "Active", "LockedHint",
             "Remote", "Seat", "VTNr", "Leader")
    p, err = _show_session(sid, props)
    if p is None:
        result["verdict"] = "UNKNOWN"
        result["note"] = "无法读取会话 %s 属性：%s" % (sid, err)
        return result

    result.update({
        "session": p.get("Id", sid), "name": p.get("Name", ""),
        "type": p.get("Type", ""), "class": p.get("Class", ""),
        "state": p.get("State", ""), "active": p.get("Active", ""),
        "locked_hint": p.get("LockedHint", ""), "remote": p.get("Remote", ""),
        "seat": p.get("Seat", ""),
    })
    leader = p.get("Leader", "")

    if p.get("Remote") != "no":
        result["verdict"] = "UNKNOWN"
        result["note"] = "远程会话（Remote=yes）无本地 seat，截图与 activate 不适用"
        return result
    if not p.get("Seat"):
        result["verdict"] = "UNKNOWN"
        result["note"] = "会话没有关联 seat（非图形登录会话）"
        return result
    if p.get("Type") not in GRAPHICAL_TYPES:
        result["verdict"] = "UNKNOWN"
        result["note"] = "非 wayland/x11 图形会话 Type=%s" % p.get("Type")
        return result

    # seat 前台会话旁证（greeter/lock-screen 类会话是锁屏强旁证）
    rc, seat_raw, _ = _run(["loginctl", "show-seat", p.get("Seat"),
                            "-p", "ActiveSession", "--value"])
    fg_class = ""
    if rc == 0 and seat_raw:
        fg_sid = seat_raw.split()[0]
        if fg_sid and fg_sid != sid:
            fgp, _ = _show_session(fg_sid, ["Class"])
            fg_class = (fgp or {}).get("Class", "")
            result["note"] = "foreground session=%s class=%s" % (fg_sid, fg_class)

    # 失活 → 可选恢复
    if p.get("Active") != "yes":
        if not recover:
            result["verdict"] = "INACTIVE"
            result["exit_code"] = EXIT_INACTIVE
            if not result["note"]:
                result["note"] = "会话不在前台，注入事件会被 logind 暂停/撤销；传 recover=True 恢复"
            return result
        ok, act_err = _activate(sid, activate_timeout)
        if not ok:
            result["verdict"] = "UNKNOWN"
            result["note"] = act_err
            return result
        result["recovered"] = True
        p2, err = _show_session(sid, props)
        if p2 is None:
            result["verdict"] = "UNKNOWN"
            result["note"] = err
            return result
        p = p2
        result.update({"state": p.get("State", ""), "active": p.get("Active", ""),
                       "locked_hint": p.get("LockedHint", "")})
        leader = p.get("Leader", "")

    # 截图（ground truth 的来源）
    own_evidence_dir = not evidence_dir
    if own_evidence_dir:
        evidence_dir = tempfile.mkdtemp(prefix="shc-evidence-")
    # agent 模式必须保留截图供视觉判读；dhash 模式默认用完即删
    persist = keep_shot or lock_mode == "agent"
    # 仅"自建目录且截图可丢弃"时登记清理：不删调用方传入的 --evidence-dir，
    # 也不删 agent 模式仍需多模态判读的截图。
    if own_evidence_dir and not persist:
        result["_cleanup_dir"] = evidence_dir
    shot = _capture(result, leader, evidence_dir, keep_shot=persist)
    if shot is None:
        result["verdict"] = "UNKNOWN"
        return result

    # 锁屏判定
    if lock_mode == "dhash":
        if not baseline_dir:
            result["verdict"] = "UNKNOWN"
            result["note"] = "lock_mode=dhash 需要提供 baseline_dir"
            return result
        label, detail, derr = _dhash_detect(
            shot, baseline_dir, max_locked_dist, margin)
        result.update({k: v for k, v in detail.items() if k in result})
        if label == "LOCKED":
            if unlock:
                rc2, _, _ = _run(["loginctl", "unlock-session", str(sid)])
                if rc2 == 0:
                    time.sleep(2)
                    shot2 = _capture(result, leader, evidence_dir, keep_shot=persist)
                    if shot2:
                        label2, detail2, _ = _dhash_detect(
                            shot2, baseline_dir, max_locked_dist, margin)
                        result.update({k: v for k, v in detail2.items() if k in result})
                        if label2 == "UNLOCKED":
                            result["verdict"] = "RECOVERED"
                            result["exit_code"] = EXIT_RECOVERED
                            result["recovered"] = True
                            return result
                result["note"] = "unlock-session 未使画面离开锁屏（锁屏程序可能忽略 Unlock 信号）"
            result["verdict"] = "LOCKED"
            result["exit_code"] = EXIT_LOCKED
            return result
        if label == "UNLOCKED":
            result["verdict"] = "RECOVERED" if result["recovered"] else "HEALTHY"
            result["exit_code"] = EXIT_RECOVERED if result["recovered"] else EXIT_HEALTHY
            return result
        result["verdict"] = "UNKNOWN"
        result["note"] = derr or "dHash 无法判定（基线缺失/距离模糊）"
        return result

    # lock_mode == "agent"：把画面交给调用方（多模态 Agent / RPA CV 原子）判读
    result["verdict"] = "NEEDS_VISUAL"
    result["exit_code"] = EXIT_UNKNOWN  # 未完成视觉确认前不放行
    extra = "；恢复后仍需视觉确认" if result["recovered"] else ""
    result["note"] = ("请读取 shot 指向的截图判读是否为锁屏界面："
                      "锁屏→按 LOCKED(退出码1)处置，桌面→按 HEALTHY(退出码0)放行%s。"
                      "截图失败不等于锁屏。" % extra)
    if fg_class in ("greeter", "lock-screen"):
        result["note"] += " 强旁证：seat 前台会话 class=%s。" % fg_class
    return result


def _format_kv(r):
    keys = ("verdict", "session", "name", "type", "class", "state", "active",
            "locked_hint", "remote", "seat", "recovered", "lock_mode",
            "d_locked", "d_unlocked", "std", "shot", "note")
    return " ".join("%s=%s" % (k, r.get(k, "")) for k in keys)


def _build_parser():
    ap = argparse.ArgumentParser(
        description="Linux 无人值守桌面会话健康前置检查（默认只读）")
    ap.add_argument("-s", "--session", default="", help="logind 会话 ID（默认自动发现）")
    ap.add_argument("-u", "--user", default="", help="自动发现时只考虑该用户")
    ap.add_argument("--recover", action="store_true",
                    help="Active=no 时执行 loginctl activate 恢复")
    ap.add_argument("--unlock", action="store_true",
                    help="dhash 判定锁屏后尝试 loginctl unlock-session")
    ap.add_argument("--lock-mode", choices=("agent", "dhash"), default="agent",
                    help="锁屏判定：agent=截图交多模态判读（默认）；dhash=本地图像哈希旁路")
    ap.add_argument("--baseline-dir", default="", help="dhash 模式的基线截图目录")
    ap.add_argument("--max-locked-dist", type=int, default=12)
    ap.add_argument("--margin", type=int, default=8)
    ap.add_argument("--activate-timeout", type=int, default=10)
    ap.add_argument("--evidence-dir", default="", help="截图留存目录（默认临时目录）")
    ap.add_argument("--keep-shot", action="store_true", help="保留截图（dhash 模式）")
    ap.add_argument("--json", dest="json_output", action="store_true",
                    help="输出 JSON（默认 KEY=VALUE）")
    return ap


def cli_main(argv=None):
    args = _build_parser().parse_args(argv)
    r = main(
        session=args.session, user=args.user, recover=args.recover,
        unlock=args.unlock, lock_mode=args.lock_mode,
        baseline_dir=args.baseline_dir, max_locked_dist=args.max_locked_dist,
        margin=args.margin, activate_timeout=args.activate_timeout,
        evidence_dir=args.evidence_dir, keep_shot=args.keep_shot,
        json_output=args.json_output,
    )
    r.pop("_seq", None)
    r.pop("_cleanup_shot", None)
    r.pop("_cleanup_dir", None)
    if args.json_output:
        print(json.dumps({k: r.get(k, "") for k in _RESULT_KEYS},
                         ensure_ascii=False))
    else:
        print(_format_kv(r))
    sys.exit(int(r.get("exit_code", EXIT_UNKNOWN)))


if __name__ == "__main__":
    cli_main()
