#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
visual_verify.py — 桌面自动化操作后的视觉回读验证（evidence + Agent 断言）
配套技能：linux-ui-visual-verify（openkylin-skills）

解决的问题：无人值守 RPA（含 AstronRPA）操作桌面后，"点击/输入是否真的生效"
不能只看返回码，必须回读屏幕做断言。本脚本只负责取证与留痕，画面判读由
多模态 Agent（或 AstronRPA 的 CV.is_image_exist 原子）完成，形成：

    capture（截图取证） -> prepare（生成断言问题） -> Agent 看图回答
    -> record（记录 yes/no/uncertain） -> report（汇总）

通道与 linux-capture-injection-probe 一致：Wayland 用 grim，X11 用 xwd+convert。
零第三方依赖。模块入口 main(**kwargs) 可被 AstronRPA Script.module 原子调用。

退出码：0 成功；4 参数/环境错误；1 report 中存在 no（断言失败）。
"""

import argparse
import datetime
import json
import os
import shutil
import subprocess
import sys


def run(cmd, env=None, timeout=15):
    try:
        p = subprocess.run(cmd, env=env, stdout=subprocess.PIPE,
                           stderr=subprocess.PIPE, timeout=timeout, check=False)
        return p.returncode, p.stderr.decode("utf-8", "replace").strip()
    except FileNotFoundError:
        return 127, "command not found: %s" % cmd[0]
    except subprocess.TimeoutExpired:
        return 124, "timeout"
    except OSError as exc:
        return 126, str(exc)


def have(cmd):
    return shutil.which(cmd) is not None


def case_dir(root, case):
    d = os.path.join(root, case)
    os.makedirs(d, exist_ok=True)
    return d


def read_latest(root, case):
    p = os.path.join(case_dir(root, case), "latest.json")
    if not os.path.exists(p):
        return None
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def write_latest(root, case, manifest):
    with open(os.path.join(case_dir(root, case), "latest.json"), "w",
              encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)


def _capture_png(out_path, region=""):
    """按当前会话类型截图。返回 (ok, tool, error)。"""
    session_type = os.environ.get("XDG_SESSION_TYPE", "")
    wayland = bool(os.environ.get("WAYLAND_DISPLAY"))
    display = os.environ.get("DISPLAY", "")

    if session_type == "wayland" or (wayland and not display):
        if not have("grim"):
            return False, "grim", "Wayland 截图需要 grim"
        cmd = ["grim", "-t", "png"]
        if region:
            cmd += ["-g", region]
        cmd.append(out_path)
        rc, err = run(cmd)
        return rc == 0, "grim", err

    if session_type == "x11" or display:
        if not have("xwd") or not have("convert"):
            return False, "xwd", "X11 截图需要 xwd 与 ImageMagick convert"
        crop = []
        if region:
            m = region.replace(",", " ").split()
            if len(m) == 4:
                crop = ["-crop", "%sx%s+%s+%s" % (m[2], m[3], m[0], m[1]),
                        "+repage"]
        env = dict(os.environ)
        try:
            with open(out_path, "wb") as out_f:
                p1 = subprocess.Popen(
                    ["xwd", "-root", "-silent", "-display", display or ":0"],
                    stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, env=env)
                p2 = subprocess.Popen(
                    ["convert", "xwd:-"] + crop + [out_path],
                    stdin=p1.stdout, stdout=subprocess.DEVNULL,
                    stderr=subprocess.PIPE, env=env)
                if p1.stdout:
                    p1.stdout.close()
                _, err = p2.communicate(timeout=15)
                p1.wait(timeout=15)
                rc = p2.returncode
        except (OSError, subprocess.TimeoutExpired) as exc:
            return False, "xwd", str(exc)
        return rc == 0, "xwd", err or ""

    return False, "", "未识别图形会话（XDG_SESSION_TYPE/DISPLAY/WAYLAND_DISPLAY）"


def act_capture(root, case, question="", region="", tag=""):
    if not case:
        return {"exit_code": 4, "error": "需要 --case"}
    ts = datetime.datetime.now().strftime("%Y%m%d-%H%M%S-%f")[:-3]
    cdir = case_dir(root, case)
    snap = os.path.join(cdir, ts)
    os.makedirs(snap, exist_ok=True)
    shot = os.path.join(snap, "shot.png")
    ok, tool, err = _capture_png(shot, region)
    if not ok:
        return {"exit_code": 4, "error": "截图失败：%s" % err, "tool": tool}
    manifest = {
        "schema": "visual-verify/v1",
        "case": case,
        "tag": tag,
        "timestamp": ts,
        "snapshot_dir": snap,
        "shot": shot,
        "tool": tool,
        "region": region,
        "session_type": os.environ.get("XDG_SESSION_TYPE", ""),
        "question": question,
        "status": "captured",
        "agent_verdict": "",
        "note": "",
    }
    with open(os.path.join(snap, "manifest.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
    write_latest(root, case, manifest)
    return {"exit_code": 0, **manifest}


def act_prepare(root, case, question="", expect=""):
    m = read_latest(root, case)
    if m is None:
        return {"exit_code": 4, "error": "案例 %s 还没有截图，请先 capture" % case}
    q = question or m.get("question") or "截图中的操作是否已按预期生效？"
    expect = (expect or "").lower()
    assertion = {
        "shot": m["shot"],
        "question": q,
        "answer_choices": ["yes", "no", "uncertain"],
        "expect": expect if expect in ("yes", "no") else "",
        "instruction": (
            "请查看截图并只回答 yes/no/uncertain：yes=画面符合预期；"
            "no=未生效或出错；uncertain=画面不足以判断（需要补拍/换通道）。"
        ),
    }
    with open(os.path.join(m["snapshot_dir"], "assertion.json"), "w",
              encoding="utf-8") as f:
        json.dump(assertion, f, ensure_ascii=False, indent=2)
    m["question"] = q
    m["status"] = "assertion_prepared"
    write_latest(root, case, m)
    return {"exit_code": 0, **assertion}


def act_record(root, case, verdict, note=""):
    verdict = (verdict or "").lower()
    if verdict not in ("yes", "no", "uncertain"):
        return {"exit_code": 4, "error": "verdict 必须是 yes/no/uncertain"}
    m = read_latest(root, case)
    if m is None:
        return {"exit_code": 4, "error": "案例 %s 没有可记录的快照" % case}
    m["agent_verdict"] = verdict
    m["note"] = note
    m["status"] = "verified"
    with open(os.path.join(m["snapshot_dir"], "manifest.json"), "w",
              encoding="utf-8") as f:
        json.dump(m, f, ensure_ascii=False, indent=2)
    write_latest(root, case, m)
    return {"exit_code": 0, "case": case, "verdict": verdict,
            "shot": m["shot"], "note": note}


def act_report(root, case=""):
    cases = [case] if case else sorted(
        d for d in os.listdir(root) if os.path.isdir(os.path.join(root, d))) \
        if os.path.isdir(root) else []
    items, yes_n, no_n, unc_n, pending = [], 0, 0, 0, 0
    for c in cases:
        cdir = os.path.join(root, c)
        for snap in sorted(os.listdir(cdir)):
            sp = os.path.join(cdir, snap)
            mf = os.path.join(sp, "manifest.json")
            if not os.path.isfile(mf):
                continue
            with open(mf, encoding="utf-8") as f:
                m = json.load(f)
            v = m.get("agent_verdict", "")
            status = m.get("status", "")
            if v == "yes":
                yes_n += 1
            elif v == "no":
                no_n += 1
            elif v == "uncertain":
                unc_n += 1
            elif status != "verified":
                pending += 1
            items.append({"case": c, "timestamp": m.get("timestamp", ""),
                          "status": status, "verdict": v or "(pending)",
                          "shot": m.get("shot", "")})
    return {
        "exit_code": 1 if no_n else 0,
        "summary": {"yes": yes_n, "no": no_n, "uncertain": unc_n,
                    "pending": pending, "total": len(items)},
        "items": items,
    }


def main(action="capture", root="evidence", case="", question="", region="",
         verdict="", note="", expect="", tag="", **_kw):
    """模块入口：action ∈ capture/prepare/record/report。"""
    if action == "capture":
        return act_capture(root, case, question, region, tag)
    if action == "prepare":
        return act_prepare(root, case, question, expect)
    if action == "record":
        return act_record(root, case, verdict, note)
    if action == "report":
        return act_report(root, case)
    return {"exit_code": 4, "error": "未知 action: %s" % action}


def cli_main(argv=None):
    ap = argparse.ArgumentParser(description="视觉回读验证：取证-断言-留痕")
    ap.add_argument("action", choices=["capture", "prepare", "record", "report"])
    ap.add_argument("--root", default="evidence", help="证据根目录（默认 ./evidence）")
    ap.add_argument("--case", default="", help="用例名")
    ap.add_argument("--question", default="", help="给视觉判读方的断言问题")
    ap.add_argument("--region", default="", help="截图区域 X,Y,W,H（grim -g / convert -crop）")
    ap.add_argument("--verdict", default="", choices=["", "yes", "no", "uncertain"])
    ap.add_argument("--note", default="")
    ap.add_argument("--expect", default="", choices=["", "yes", "no"])
    ap.add_argument("--tag", default="")
    args = ap.parse_args(argv)
    result = main(action=args.action, root=args.root, case=args.case,
                  question=args.question, region=args.region,
                  verdict=args.verdict, note=args.note, expect=args.expect,
                  tag=args.tag)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    sys.exit(int(result.get("exit_code", 4)))


if __name__ == "__main__":
    cli_main()
