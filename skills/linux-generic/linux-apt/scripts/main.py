#!/usr/bin/env python3
# SPDX-License-Identifier: MulanPSL-2.0
# Copyright (c) 2026 openKylin Community contributors
# linux-apt is licensed under Mulan PSL v2.
# You can use this software according to the terms and conditions of the Mulan PSL v2.
# You may obtain a copy of Mulan PSL v2 at: http://license.coscl.org.cn/MulanPSL2
# THIS SOFTWARE IS PROVIDED ON AN "AS IS" BASIS, WITHOUT WARRANTIES OF ANY KIND.
"""
linux-apt —— openKylin / Debian 系 apt 包管理安全封装

只读子命令（无需 root）：
  search <关键词...>     搜索软件包并标注是否已安装
  show <包名>            版本、来源、候选版本、描述
  list-upgradable        列出可升级包（标注安全更新）
  health                 健康巡检：刷新索引 + 可升级数 + 安全更新 + 依赖损坏 + 磁盘空间
  simulate <操作> ...    仅模拟 install/remove/upgrade/autoremove，展示变更计划

变更子命令（需 root/sudo，默认先模拟并要求确认；--yes 跳过确认）：
  update                 刷新软件源索引
  install <包名...>      安装
  remove <包名...>       卸载（--purge 连配置一起删）
  upgrade                升级（--full 使用 full-upgrade，允许删除包）
  autoremove             清理不再需要的依赖
  clean                  清理 /var/cache/apt/archives 下载缓存

退出码：0 正常；1 巡检有警告/操作失败；2 巡检严重；3 参数或环境错误；4 需要用户确认（非交互且未加 --yes）；5 安全策略拒绝
只用 Python 3 标准库；不读取或保存任何密码/密钥；从不使用 --allow-unauthenticated 等绕过签名的参数。
"""
import argparse
import datetime as _dt
import fnmatch
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
CONFIG_PATH = SKILL_DIR / "config.json"

DEFAULT_SETTINGS = {
    "history_file": "~/.local/state/openkylin-skills/linux-apt/history.jsonl",
    "search_limit": 30,
    "disk_paths": ["/", "/var", "/boot", "/tmp"],
    "disk_warn_free_percent": 15,
    "disk_crit_free_percent": 5,
    "disk_warn_free_mb": 2048,
    "disk_crit_free_mb": 500,
    "boot_crit_free_mb": 100,
    "index_stale_days": 7,
    "apt_cache_warn_mb": 1024,
    "upgradable_warn_count": 50,
    "protected_packages": ["apt", "dpkg", "libc6", "systemd", "systemd-sysv", "sudo", "bash",
                           "login", "passwd", "base-files", "openkylin-*", "ukui-session-manager",
                           "ukui-desktop-environment", "network-manager", "linux-image-generic*",
                           "grub-*", "shim-signed"],
    "command_timeout_sec": 3600,
}

ERROR_HINTS = [
    (r"Could not get lock|Unable to acquire the dpkg frontend lock|is held by process", "apt/dpkg 锁被占用",
     "有其他包管理进程在运行（软件商店、自动更新、另一个终端）。等待其结束后重试，不要手动删除锁文件"),
    (r"Unable to locate package|has no installation candidate", "找不到软件包",
     "先执行 update 刷新索引，再用 search 确认准确包名"),
    (r"dpkg was interrupted", "dpkg 上次被中断",
     "需执行 `sudo dpkg --configure -a` 修复（属于变更操作，先征得用户同意）"),
    (r"Unmet dependencies|held broken packages|Depends: .* but", "依赖冲突",
     "执行 `simulate install -f` 查看修复方案；检查是否混用了非 openKylin 软件源"),
    (r"Temporary failure resolving|Could not resolve|Failed to fetch|Connection timed out", "网络或软件源不可达",
     "检查网络/DNS，确认 /etc/apt/sources.list 中的 openKylin 源地址可访问"),
    (r"NO_PUBKEY|is not signed|EXPKEYSIG|The following signatures were invalid", "软件源签名校验失败",
     "补全该源的官方签名公钥；切勿使用 --allow-unauthenticated 或 trusted=yes 绕过校验"),
    (r"Hash Sum mismatch|File has unexpected size", "索引校验和不匹配",
     "镜像同步中常见，稍后重试 update；必要时清理 /var/lib/apt/lists/partial"),
    (r"No space left on device|You don't have enough free space", "磁盘空间不足",
     "执行 clean / autoremove 释放空间，或清理大文件后重试"),
    (r"a password is required|a terminal is required|sudo: no tty", "需要 sudo 密码",
     "请用户在终端中手动执行命令，或以有权限的方式运行；Agent 不应索取、保存密码"),
    (r"E: Sub-process /usr/bin/dpkg returned an error code", "dpkg 安装/配置失败",
     "查看上方具体报错的包，必要时执行 `sudo dpkg --configure -a` / `sudo apt-get -f install`"),
]


def load_settings():
    s = dict(DEFAULT_SETTINGS)
    try:
        with open(CONFIG_PATH, encoding="utf-8") as f:
            s.update(json.load(f).get("settings", {}))
    except (OSError, ValueError):
        pass
    return s


def c_env(extra=None):
    env = dict(os.environ)
    env.update({"LC_ALL": "C", "LANG": "C", "LANGUAGE": "C"})
    if extra:
        env.update(extra)
    return env


def run(cmd, timeout=600, env=None):
    try:
        p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                           timeout=timeout, env=env or c_env(), errors="replace")
        return p.returncode, p.stdout
    except FileNotFoundError:
        return 127, f"command not found: {cmd[0]}"
    except subprocess.TimeoutExpired:
        return 124, "timeout"


def is_root():
    return os.geteuid() == 0


def priv_prefix(interactive):
    """返回提权前缀。非交互时使用 sudo -n，避免卡在密码提示上。"""
    if is_root():
        return []
    if not shutil.which("sudo"):
        return None
    return ["sudo"] if interactive else ["sudo", "-n"]


def can_sudo_noninteractive():
    if is_root():
        return True
    if not shutil.which("sudo"):
        return False
    rc, _ = run(["sudo", "-n", "true"], timeout=10)
    return rc == 0


def explain_error(text):
    hits = []
    for pat, cat, hint in ERROR_HINTS:
        if re.search(pat, text):
            hits.append({"category": cat, "hint": hint})
    return hits


def valid_pkg_names(names):
    bad = [n for n in names if not re.fullmatch(r"[a-z0-9][a-z0-9.+\-]*(:[a-z0-9]+)?(=[\w.+~:\-]+)?(/[\w.\-]+)?", n)]
    return bad


def installed_set(names=None):
    rc, out = run(["dpkg-query", "-W", "-f=${Package}\t${db:Status-Abbrev}\t${Version}\n"] + (names or []))
    res = {}
    for line in out.splitlines():
        parts = line.split("\t")
        if len(parts) == 3 and parts[1].startswith("ii"):
            res[parts[0]] = parts[2]
    return res


def record_history(settings, entry):
    try:
        p = Path(os.path.expanduser(settings["history_file"]))
        p.parent.mkdir(parents=True, exist_ok=True)
        entry["time"] = _dt.datetime.now().isoformat(timespec="seconds")
        with open(p, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    except OSError:
        pass


def emit(args, data, text_lines):
    if args.json:
        print(json.dumps(data, ensure_ascii=False, indent=2))
    else:
        print("\n".join(text_lines))


# ------------------------------------------------------------------ 只读
def cmd_search(args, s):
    terms = args.terms
    rc, out = run(["apt-cache", "search", "--"] + terms)
    if rc != 0:
        print(out, file=sys.stderr)
        return 1
    rows = []
    for line in out.splitlines():
        if " - " in line:
            name, desc = line.split(" - ", 1)
            rows.append({"package": name.strip(), "summary": desc.strip()})
    if args.names_only:
        rows = [r for r in rows if all(t.lower() in r["package"].lower() for t in terms)]
    # 名称完全匹配/前缀匹配优先
    key = terms[0].lower()
    rows.sort(key=lambda r: (r["package"] != key, not r["package"].startswith(key), r["package"]))
    total = len(rows)
    rows = rows[: args.limit or s["search_limit"]]
    inst = installed_set([r["package"] for r in rows]) if rows else {}
    for r in rows:
        r["installed"] = inst.get(r["package"])
    lines = [f"搜索「{' '.join(terms)}」共 {total} 条，显示前 {len(rows)} 条："]
    for r in rows:
        mark = f"[已安装 {r['installed']}]" if r["installed"] else ""
        lines.append(f"  {r['package']:<40} {mark} {r['summary']}")
    if not rows:
        lines.append("  （无结果：可先 update 刷新索引，或换关键词）")
    emit(args, {"query": terms, "total": total, "results": rows}, lines)
    return 0


def cmd_show(args, s):
    pkg = args.package
    if valid_pkg_names([pkg]):
        print(f"非法包名：{pkg}", file=sys.stderr)
        return 3
    rc, pol = run(["apt-cache", "policy", pkg])
    info = {"package": pkg}
    m = re.search(r"Installed: (\S+)", pol)
    info["installed"] = None if (not m or m.group(1) == "(none)") else m.group(1)
    m = re.search(r"Candidate: (\S+)", pol)
    info["candidate"] = None if (not m or m.group(1) == "(none)") else m.group(1)
    rc2, show = run(["apt-cache", "show", "--no-all-versions", pkg])
    for fld in ("Version", "Section", "Installed-Size", "Maintainer", "Depends", "Homepage"):
        mm = re.search(rf"^{fld}: (.*)$", show, re.M)
        if mm:
            info[fld.lower().replace("-", "_")] = mm.group(1)
    mm = re.search(r"^Description(?:-\w+)?: (.*)$", show, re.M)
    info["description"] = mm.group(1) if mm else None
    sources = re.findall(r"^\s+\d+ (\S+ \S+ \S+)", pol, re.M)
    info["sources"] = sorted(set(sources))
    if not info["candidate"] and not info["installed"]:
        emit(args, info, [f"未找到软件包 {pkg}（或当前软件源无候选版本）。建议先 update，再 search。"])
        return 1
    lines = [f"📦 {pkg}",
             f"  已安装：{info['installed'] or '未安装'}",
             f"  候选版本：{info['candidate'] or '无'}"
             + ("（可升级）" if info["installed"] and info["candidate"] and info["installed"] != info["candidate"] else ""),
             f"  分类：{info.get('section', '-')}  安装大小：{info.get('installed_size', '-')} KB",
             f"  说明：{info.get('description') or '-'}",
             f"  依赖：{info.get('depends', '-')}",
             f"  来源：{'; '.join(info['sources']) or '-'}"]
    emit(args, info, lines)
    return 0


def get_upgradable():
    rc, out = run(["apt", "list", "--upgradable"])
    items = []
    for line in out.splitlines():
        m = re.match(r"^(\S+?)/(\S+) (\S+) (\S+) \[upgradable from: ([^\]]+)\]", line)
        if m:
            items.append({"package": m.group(1), "suite": m.group(2), "new": m.group(3),
                          "arch": m.group(4), "old": m.group(5),
                          "security": "security" in m.group(2)})
    return items


def cmd_list_upgradable(args, s):
    items = get_upgradable()
    sec = [i for i in items if i["security"]]
    lines = [f"可升级 {len(items)} 个（其中安全更新 {len(sec)} 个）："]
    for i in items:
        lines.append(f"  {'🔒' if i['security'] else '  '} {i['package']:<36} {i['old']} → {i['new']}  ({i['suite']})")
    if not items:
        lines = ["✅ 没有可升级的软件包（如索引较旧，可先执行 update）"]
    emit(args, {"count": len(items), "security_count": len(sec), "packages": items}, lines)
    return 0


# ------------------------------------------------------------------ 模拟 & 计划
def simulate(op, pkgs=None, extra=None):
    cmd = ["apt-get", "-s", "-o", "Debug::NoLocking=1"]
    cmd += {"install": ["install"], "remove": ["remove"], "purge": ["purge"], "upgrade": ["upgrade"],
            "full-upgrade": ["dist-upgrade"], "autoremove": ["autoremove"], "fix": ["install", "-f"]}[op]
    cmd += (extra or []) + (pkgs or [])
    rc, out = run(cmd)
    plan = {"install": [], "upgrade": [], "remove": [], "summary": "", "ok": rc == 0, "raw_tail": ""}
    for line in out.splitlines():
        m = re.match(r"^Inst (\S+) (?:\[(\S+)\] )?\((\S+)", line)
        if m:
            (plan["upgrade"] if m.group(2) else plan["install"]).append(
                {"package": m.group(1), "old": m.group(2), "new": m.group(3)})
            continue
        m = re.match(r"^(?:Remv|Purg) (\S+)(?: \[(\S+)\])?", line)
        if m:
            plan["remove"].append({"package": m.group(1), "old": m.group(2)})
            continue
        if re.match(r"^\d+ upgraded, \d+ newly installed", line):
            plan["summary"] = line.strip()
    if rc != 0:
        plan["raw_tail"] = "\n".join(out.strip().splitlines()[-15:])
        plan["errors"] = explain_error(out)
    return plan


def protected_hits(plan, s):
    hits = []
    for r in plan["remove"]:
        name = r["package"].split(":")[0]
        if any(fnmatch.fnmatch(name, pat) for pat in s["protected_packages"]):
            hits.append(name)
    return hits


def plan_lines(plan):
    lines = []
    if plan["install"]:
        lines.append(f"  新安装 {len(plan['install'])}：" + ", ".join(f"{p['package']}({p['new']})" for p in plan["install"][:40]))
    if plan["upgrade"]:
        lines.append(f"  升级 {len(plan['upgrade'])}：" + ", ".join(f"{p['package']}({p['old']}→{p['new']})" for p in plan["upgrade"][:40]))
    if plan["remove"]:
        lines.append(f"  ⚠️ 删除 {len(plan['remove'])}：" + ", ".join(p["package"] for p in plan["remove"][:40]))
    if len(plan["install"]) > 40 or len(plan["upgrade"]) > 40 or len(plan["remove"]) > 40:
        lines.append("  （列表过长已截断，完整内容见 --json 输出）")
    if plan["summary"]:
        lines.append(f"  汇总：{plan['summary']}")
    if not (plan["install"] or plan["upgrade"] or plan["remove"]):
        lines.append("  无需变更。")
    return lines


def cmd_simulate(args, s):
    op = args.op
    if op in ("install", "remove", "purge") and not args.packages:
        print("install/remove/purge 需要包名", file=sys.stderr)
        return 3
    bad = valid_pkg_names(args.packages or [])
    if bad:
        print(f"非法包名：{bad}", file=sys.stderr)
        return 3
    plan = simulate(op, args.packages)
    plan["protected"] = protected_hits(plan, s)
    lines = [f"模拟 {op} {' '.join(args.packages or [])}："] + (plan_lines(plan) if plan["ok"] else [])
    if plan["protected"]:
        lines.append(f"  ⛔ 计划会删除受保护的关键包：{plan['protected']}")
    if not plan["ok"]:
        lines.append("  ❌ 模拟失败：\n" + plan["raw_tail"])
        for e in plan.get("errors", []):
            lines.append(f"  ↳ [{e['category']}] {e['hint']}")
    emit(args, plan, lines)
    return 0 if plan["ok"] else 1


# ------------------------------------------------------------------ 变更执行
def confirm(args, question):
    """--yes 直接通过；交互终端询问；非交互且无 --yes 返回 None（需要外部确认）。"""
    if args.yes:
        return True
    if not sys.stdin.isatty():
        return None
    try:
        ans = input(f"{question} [y/N] ").strip().lower()
    except EOFError:
        return None
    return ans in ("y", "yes", "是")


def execute(args, s, op_name, apt_args, plan=None):
    interactive = sys.stdin.isatty() and not args.json
    prefix = priv_prefix(interactive)
    if prefix is None:
        print("⛔ 需要 root 权限且系统没有 sudo", file=sys.stderr)
        return 3
    cmd = prefix + ["apt-get"] + apt_args
    if args.yes:
        cmd.insert(len(prefix) + 1, "-y")
    # 保留本地已修改的配置文件，避免 dpkg 交互提问卡住
    cmd[len(prefix) + 1:len(prefix) + 1] = ["-o", "Dpkg::Options::=--force-confdef",
                                           "-o", "Dpkg::Options::=--force-confold"]
    env = c_env({"DEBIAN_FRONTEND": "noninteractive"} if (args.yes or not interactive) else None)
    if not args.json:
        print(f"$ {' '.join(cmd)}")
    start = time.time()
    if interactive and not args.json:
        try:
            rc = subprocess.run(cmd, env=env, timeout=int(s["command_timeout_sec"])).returncode
            out = ""
        except subprocess.TimeoutExpired:
            rc, out = 124, "timeout"
    else:
        rc, out = run(cmd, timeout=int(s["command_timeout_sec"]), env=env)
        if not args.json:
            print(out[-4000:])
    result = {"operation": op_name, "command": " ".join(cmd), "exit_code": rc, "success": rc == 0,
              "duration_sec": round(time.time() - start, 1)}
    if plan:
        result["plan"] = {k: plan[k] for k in ("install", "upgrade", "remove", "summary")}
    if rc != 0:
        result["errors"] = explain_error(out) or [{"category": "未知错误", "hint": "查看输出中的 E: 行"}]
        result["output_tail"] = "\n".join(out.strip().splitlines()[-20:])
    record_history(s, {k: result[k] for k in ("operation", "command", "exit_code", "success")})
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(f"\n{'✅' if rc == 0 else '❌'} {op_name} {'完成' if rc == 0 else '失败'}（退出码 {rc}，{result['duration_sec']}s）")
        for e in result.get("errors", []):
            print(f"  ↳ [{e['category']}] {e['hint']}")
    return 0 if rc == 0 else 1


def guarded_change(args, s, sim_op, apt_args, pkgs=None, title=""):
    bad = valid_pkg_names(pkgs or [])
    if bad:
        print(f"非法包名：{bad}", file=sys.stderr)
        return 3
    plan = simulate(sim_op, pkgs)
    plan["protected"] = protected_hits(plan, s)
    head = [f"== {title} 变更计划（模拟）=="] + (plan_lines(plan) if plan["ok"] else [])
    if not plan["ok"]:
        out = {"operation": sim_op, "stage": "simulate", "plan": plan}
        emit(args, out, head + ["❌ 模拟失败，未执行任何变更：", plan["raw_tail"]]
             + [f"  ↳ [{e['category']}] {e['hint']}" for e in plan.get("errors", [])])
        return 1
    if plan["protected"] and not args.allow_protected:
        emit(args, {"operation": sim_op, "stage": "policy", "refused": True, "plan": plan},
             head + [f"⛔ 计划会删除受保护的关键包 {plan['protected']}，已拒绝执行。",
                     "  如用户明确知晓风险，可加 --allow-protected 并配合 --yes 重新执行。"])
        return 5
    if not (plan["install"] or plan["upgrade"] or plan["remove"]):
        emit(args, {"operation": sim_op, "stage": "noop", "plan": plan}, head + ["✅ 无需变更。"])
        return 0
    if args.dry_run:
        emit(args, {"operation": sim_op, "stage": "dry-run", "plan": plan}, head + ["（--dry-run：仅展示计划，未执行）"])
        return 0
    if not args.json:
        print("\n".join(head))
    ok = confirm(args, "确认执行以上变更？")
    if ok is None:
        msg = ["", "⏸ 需要用户确认：当前为非交互环境且未加 --yes。",
               "  请把上面的变更计划给用户确认，同意后追加 --yes 重新执行。"]
        if args.json:
            print(json.dumps({"operation": sim_op, "stage": "need-confirm", "plan": plan}, ensure_ascii=False, indent=2))
        else:
            print("\n".join(msg))
        return 4
    if not ok:
        print("已取消，未做任何变更。")
        return 0
    return execute(args, s, sim_op, apt_args, plan)


def cmd_install(args, s):
    extra = ["--no-install-recommends"] if args.no_recommends else []
    return guarded_change(args, s, "install", ["install"] + extra + args.packages, args.packages,
                          f"安装 {' '.join(args.packages)}")


def cmd_remove(args, s):
    op = "purge" if args.purge else "remove"
    return guarded_change(args, s, op, [op] + args.packages, args.packages, f"{'彻底卸载' if args.purge else '卸载'} {' '.join(args.packages)}")


def cmd_upgrade(args, s):
    op = "full-upgrade" if args.full else "upgrade"
    return guarded_change(args, s, op, ["dist-upgrade" if args.full else "upgrade"], None,
                          "完整升级(full-upgrade)" if args.full else "升级(upgrade)")


def cmd_autoremove(args, s):
    return guarded_change(args, s, "autoremove", ["autoremove"] + (["--purge"] if args.purge else []), None, "清理无用依赖")


def cmd_update(args, s):
    return execute(args, s, "update", ["update"])


def cache_size_mb():
    total = 0
    for f in Path("/var/cache/apt/archives").glob("*.deb"):
        try:
            total += f.stat().st_size
        except OSError:
            pass
    return round(total / 1024 / 1024, 1)


def cmd_clean(args, s):
    size = cache_size_mb()
    if args.dry_run or size == 0:
        emit(args, {"cache_mb": size}, [f"apt 下载缓存约 {size} MB" + ("（--dry-run，未清理）" if args.dry_run else "，无需清理")])
        return 0
    if not args.json:
        print(f"将清理 apt 下载缓存约 {size} MB（不影响已安装软件）")
    ok = confirm(args, "确认清理？")
    if ok is None:
        print("⏸ 需要用户确认：同意后追加 --yes 重新执行。")
        return 4
    if not ok:
        return 0
    return execute(args, s, "clean", ["clean"])


# ------------------------------------------------------------------ 健康巡检
def os_release():
    info = {}
    try:
        for line in Path("/etc/os-release").read_text().splitlines():
            if "=" in line:
                k, v = line.split("=", 1)
                info[k] = v.strip().strip('"')
    except OSError:
        pass
    return info


def index_age_days():
    newest = 0
    for f in Path("/var/lib/apt/lists").glob("*Release"):
        try:
            newest = max(newest, f.stat().st_mtime)
        except OSError:
            pass
    stamp = Path("/var/lib/apt/periodic/update-success-stamp")
    if stamp.exists():
        newest = max(newest, stamp.stat().st_mtime)
    return None if newest == 0 else round((time.time() - newest) / 86400, 1)


def list_sources():
    entries = []
    files = [Path("/etc/apt/sources.list")] + sorted(Path("/etc/apt/sources.list.d").glob("*.list"))
    for f in files:
        try:
            for line in f.read_text(errors="replace").splitlines():
                line = line.strip()
                if line.startswith("deb ") or line.startswith("deb-src "):
                    entries.append(line)
        except OSError:
            pass
    for f in sorted(Path("/etc/apt/sources.list.d").glob("*.sources")):
        try:
            txt = f.read_text(errors="replace")
            for block in re.split(r"\n\s*\n", txt):
                if re.search(r"^Enabled:\s*no", block, re.M | re.I):
                    continue
                uri = re.search(r"^URIs:\s*(.*)$", block, re.M)
                suites = re.search(r"^Suites:\s*(.*)$", block, re.M)
                if uri:
                    entries.append(f"{uri.group(1)} {suites.group(1) if suites else ''}".strip())
        except OSError:
            pass
    return entries


def disk_checks(s):
    res, seen = [], set()
    for p in s["disk_paths"]:
        if not os.path.exists(p):
            continue
        try:
            dev = os.stat(p).st_dev
            if dev in seen:
                continue
            seen.add(dev)
            du = shutil.disk_usage(p)
        except OSError:
            continue
        free_mb = du.free / 1024 / 1024
        pct = du.free / du.total * 100 if du.total else 100
        level = "ok"
        if p == "/boot":
            if free_mb < s["boot_crit_free_mb"]:
                level = "crit"
            elif pct < s["disk_warn_free_percent"]:
                level = "warn"
        else:
            if pct < s["disk_crit_free_percent"] or free_mb < s["disk_crit_free_mb"]:
                level = "crit"
            elif pct < s["disk_warn_free_percent"] or free_mb < s["disk_warn_free_mb"]:
                level = "warn"
        res.append({"path": p, "total_gb": round(du.total / 1024 ** 3, 1), "free_gb": round(free_mb / 1024, 2),
                    "free_percent": round(pct, 1), "level": level})
    return res


def cmd_health(args, s):
    checks = []

    def add(level, item, msg, hint=""):
        checks.append({"level": level, "item": item, "msg": msg, "hint": hint})

    osr = os_release()
    distro = osr.get("PRETTY_NAME", "unknown")
    codename = osr.get("VERSION_CODENAME", "")
    add("info", "系统", f"{distro}（代号 {codename or '-'}）")
    if osr.get("ID", "").lower() != "openkylin":
        add("info", "系统", "当前不是 openKylin，巡检按通用 Debian/apt 规则进行")

    # 1. 刷新索引
    if args.no_update:
        add("info", "索引刷新", "按要求跳过 apt update")
    elif can_sudo_noninteractive():
        prefix = [] if is_root() else ["sudo", "-n"]
        rc, out = run(prefix + ["apt-get", "update", "-q"], timeout=900)
        if rc == 0 and "W:" not in out and "E:" not in out:
            add("ok", "索引刷新", "apt update 成功")
        elif rc == 0:
            warns = [l for l in out.splitlines() if l.startswith(("W:", "E:"))][:5]
            add("warn", "索引刷新", "apt update 完成但有警告：" + " | ".join(warns),
                "; ".join(e["hint"] for e in explain_error(out)))
        else:
            hints = explain_error(out)
            add("crit", "索引刷新", "apt update 失败：" + " | ".join(out.strip().splitlines()[-3:]),
                "; ".join(h["hint"] for h in hints))
    else:
        add("warn", "索引刷新", "无免密 sudo 权限，未刷新索引，以下结果基于本地缓存",
            "可让用户在终端执行 `sudo apt update` 后再巡检，或加 --no-update")

    age = index_age_days()
    if age is None:
        add("warn", "索引时效", "未找到本地软件源索引", "执行 update")
    elif age > s["index_stale_days"]:
        add("warn", "索引时效", f"索引已 {age} 天未更新", "执行 update")
    else:
        add("ok", "索引时效", f"索引更新于 {age} 天前")

    srcs = list_sources()
    ok_src = [e for e in srcs if "openkylin" in e.lower()]
    add("info", "软件源", f"启用 {len(srcs)} 条，其中 openKylin 官方/镜像 {len(ok_src)} 条")
    if osr.get("ID", "").lower() == "openkylin" and srcs and len(ok_src) < len(srcs):
        add("warn", "软件源", f"存在 {len(srcs) - len(ok_src)} 条第三方源，混用可能导致依赖冲突",
            "检查 /etc/apt/sources.list.d/ 下的第三方源")

    # 2. 可升级
    ups = get_upgradable()
    sec = [u for u in ups if u["security"]]
    if sec:
        add("warn", "安全更新", f"{len(sec)} 个安全更新待安装：" + ", ".join(u["package"] for u in sec[:10]),
            "尽快执行 upgrade（先模拟确认）")
    if len(ups) >= s["upgradable_warn_count"]:
        add("warn", "可升级", f"{len(ups)} 个包可升级，积压较多", "执行 `upgrade --dry-run` 查看计划")
    elif ups:
        add("info", "可升级", f"{len(ups)} 个包可升级")
    else:
        add("ok", "可升级", "系统已是最新")

    # 3. 损坏 / 中断 / 锁定
    rc, out = run(["dpkg", "--audit"])
    if out.strip():
        add("crit", "dpkg 状态", "存在未完成配置或损坏的包：" + out.strip().splitlines()[0][:200],
            "执行 `sudo dpkg --configure -a`（需用户确认）")
    else:
        add("ok", "dpkg 状态", "无中断或半安装的包")
    rc, out = run(["apt-get", "check", "-o", "Debug::NoLocking=1"])
    if rc != 0:
        add("crit", "依赖完整性", "apt-get check 失败：" + " | ".join(out.strip().splitlines()[-2:]),
            "执行 `simulate fix` 查看修复方案")
    else:
        add("ok", "依赖完整性", "依赖关系完整")
    rc, out = run(["apt-mark", "showhold"])
    holds = out.split()
    if holds:
        add("info", "锁定版本", f"{len(holds)} 个包被 hold：{', '.join(holds[:10])}")

    auto = simulate("autoremove")
    if auto["remove"]:
        add("info", "无用依赖", f"{len(auto['remove'])} 个包可自动清理", "执行 `autoremove --dry-run` 查看")

    # 4. 磁盘
    for d in disk_checks(s):
        msg = f"{d['path']} 剩余 {d['free_gb']} GB / {d['total_gb']} GB（{d['free_percent']}%）"
        hint = "清理空间：autoremove、clean、删除旧内核或大文件" if d["level"] != "ok" else ""
        add(d["level"], "磁盘空间", msg, hint)
    cmb = cache_size_mb()
    if cmb >= s["apt_cache_warn_mb"]:
        add("warn", "下载缓存", f"apt 缓存 {cmb} MB", "执行 clean 释放")
    if Path("/var/run/reboot-required").exists() or Path("/run/reboot-required").exists():
        add("warn", "重启", "系统提示需要重启以完成更新")

    levels = [c["level"] for c in checks]
    overall = "crit" if "crit" in levels else ("warn" if "warn" in levels else "ok")
    report = {"time": _dt.datetime.now().isoformat(timespec="seconds"), "distro": distro,
              "codename": codename, "overall": overall, "upgradable": len(ups),
              "security_updates": len(sec), "checks": checks}
    icon = {"ok": "✅", "warn": "⚠️", "crit": "❌", "info": "ℹ️"}
    lines = [f"# apt 健康巡检报告", "", f"- 时间：{report['time']}", f"- 系统：{distro}",
             f"- 总体：{icon[overall]} {({'ok': '健康', 'warn': '需关注', 'crit': '严重'})[overall]}",
             f"- 可升级：{len(ups)}（安全更新 {len(sec)}）", "",
             "| 状态 | 检查项 | 结果 | 建议 |", "|---|---|---|---|"]
    for c in checks:
        lines.append(f"| {icon[c['level']]} | {c['item']} | {c['msg']} | {c['hint'] or '-'} |")
    if args.report:
        Path(args.report).parent.mkdir(parents=True, exist_ok=True)
        Path(args.report).write_text("\n".join(lines) + "\n", encoding="utf-8")
        report["report_file"] = str(Path(args.report).resolve())
        lines.append(f"\n报告已保存：{report['report_file']}")
    emit(args, report, lines)
    return {"ok": 0, "warn": 1, "crit": 2}[overall]


# ------------------------------------------------------------------ CLI
def main():
    s = load_settings()
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--json", action="store_true", default=argparse.SUPPRESS, help="JSON 输出")
    change = argparse.ArgumentParser(add_help=False)
    change.add_argument("--yes", "-y", action="store_true", help="跳过确认（仅在用户已明确同意后使用）")
    change.add_argument("--dry-run", action="store_true", help="只模拟并展示变更计划")
    change.add_argument("--allow-protected", action="store_true", help="允许删除受保护的关键包（高风险）")

    ap = argparse.ArgumentParser(description="openKylin/Debian apt 包管理安全封装", parents=[common])
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("search", parents=[common], help="搜索软件包")
    p.add_argument("terms", nargs="+")
    p.add_argument("--limit", type=int)
    p.add_argument("--names-only", action="store_true", help="只匹配包名")
    p.set_defaults(func=cmd_search)

    p = sub.add_parser("show", parents=[common], help="查看包详情")
    p.add_argument("package")
    p.set_defaults(func=cmd_show)

    p = sub.add_parser("list-upgradable", parents=[common], help="列出可升级包")
    p.set_defaults(func=cmd_list_upgradable)

    p = sub.add_parser("simulate", parents=[common], help="仅模拟操作")
    p.add_argument("op", choices=["install", "remove", "purge", "upgrade", "full-upgrade", "autoremove", "fix"])
    p.add_argument("packages", nargs="*")
    p.set_defaults(func=cmd_simulate)

    p = sub.add_parser("health", parents=[common], help="健康巡检")
    p.add_argument("--no-update", action="store_true", help="不执行 apt update")
    p.add_argument("--report", help="把 Markdown 报告保存到该路径")
    p.set_defaults(func=cmd_health)

    p = sub.add_parser("update", parents=[common], help="刷新索引")
    p.set_defaults(func=cmd_update, yes=True, dry_run=False, allow_protected=False)

    p = sub.add_parser("install", parents=[common, change], help="安装软件包")
    p.add_argument("packages", nargs="+")
    p.add_argument("--no-recommends", action="store_true")
    p.set_defaults(func=cmd_install)

    p = sub.add_parser("remove", parents=[common, change], help="卸载软件包")
    p.add_argument("packages", nargs="+")
    p.add_argument("--purge", action="store_true")
    p.set_defaults(func=cmd_remove)

    p = sub.add_parser("upgrade", parents=[common, change], help="升级系统")
    p.add_argument("--full", action="store_true", help="full-upgrade（可能删除包）")
    p.set_defaults(func=cmd_upgrade)

    p = sub.add_parser("autoremove", parents=[common, change], help="清理无用依赖")
    p.add_argument("--purge", action="store_true")
    p.set_defaults(func=cmd_autoremove)

    p = sub.add_parser("clean", parents=[common, change], help="清理下载缓存")
    p.set_defaults(func=cmd_clean)

    args = ap.parse_args()
    if not hasattr(args, "json"):
        args.json = False
    if not shutil.which("apt-get"):
        print("⛔ 未找到 apt-get：本技能只适用于 openKylin / Debian / Ubuntu 等 apt 系发行版", file=sys.stderr)
        return 3
    try:
        return args.func(args, s)
    except KeyboardInterrupt:
        return 130


if __name__ == "__main__":
    sys.exit(main())
