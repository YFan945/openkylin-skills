#!/usr/bin/env python3
"""
openKylin 部署体检医生 v1.1 - 诊断与修复脚本 (openkylin-deploy-doctor)

在 openKylin / 银河麒麟等 OSTree 分层布局系统上，对 Docker 容器栈部署的
常见坑位做诊断，输出结构化 JSON 或人可读文本报告，并可一键生成修复脚本。

默认只读、无副作用。--generate-fix 生成的修复脚本也需用户确认后才执行。

用法:
    python3 main.py                          # 全身体检（文本报告）
    python3 main.py --json report.json        # JSON 报告落盘
    python3 main.py --text                    # 彩色文本报告
    python3 main.py --check accelerator       # 只测镜像源连通性
    python3 main.py --check ports             # 只测端口冲突
    python3 main.py --check daemon-config     # 只测 dockerd 配置路径
    python3 main.py --generate-fix fix.sh      # 生成修复脚本（不执行）
    python3 main.py --project-dir ./astron    # 指定 compose 项目目录

依赖: docker/systemctl/curl(可选) / python3 标准库
"""

import argparse
import json
import os
import shutil
import socket
import subprocess
import sys
from pathlib import Path

CONFIG_PATH = Path(__file__).resolve().parent.parent / "config.json"

# 默认参数（config.json 不存在时回退）
DEFAULTS = {
    "dockerd_path_candidates": [
        "/usr/bin/dockerd",
        "/var/opt/system/bin/dockerd",
    ],
    "docker_cli_path_candidates": [
        "/usr/bin/docker",
        "/var/opt/system/bin/docker",
        "/usr/local/bin/docker",
    ],
    "daemon_json_candidates": [
        "/etc/docker/daemon.json",
        "/opt/system/conf/docker/daemon.json",
    ],
    "mirror_sources": [
        {"name": "dao", "url": "https://docker.m.daocloud.io"},
        {"name": "ghcr", "url": "https://ghcr.io"},
        {"name": "dockerhub", "url": "https://registry-1.docker.io"},
    ],
    "github_raw_alternatives": [
        "https://cdn.jsdelivr.net/gh/{owner}/{repo}@{ref}/{path}",
        "https://ghproxy.net/https://raw.githubusercontent.com/{owner}/{repo}/{ref}/{path}",
    ],
    "common_occupied_ports": [80, 443, 3000, 8000, 8001, 8002, 8080, 3306, 5432, 6379, 9000],
    "disk_min_gb": 10,
}


def load_config():
    try:
        with open(CONFIG_PATH, "r", encoding="utf-8") as f:
            cfg = json.load(f)
        checks = cfg.get("checks", {})
        result = {}
        for key in DEFAULTS:
            result[key] = checks.get(key, DEFAULTS[key])
        return result
    except Exception:
        return dict(DEFAULTS)


def run(cmd, timeout=15):
    """运行 shell 命令，返回 (returncode, stdout, stderr)"""
    try:
        r = subprocess.run(
            cmd, shell=True, capture_output=True, text=True, timeout=timeout
        )
        return r.returncode, r.stdout.strip(), r.stderr.strip()
    except subprocess.TimeoutExpired:
        return 124, "", "timeout"
    except Exception as e:
        return -1, "", str(e)


def _http_reachable(http_code):
    """判断 curl 的 http_code 是否代表真正可达。

    坑：curl -w '%{http_code}' 在连接失败时输出 000，若命令再带
    '|| echo 000' 会叠加成 '000000'。必须用数值判断而非字符串比较，
    否则 '000000' 会被误判为可达（v1.1.0 的真实 bug，真机验证时发现）。
    """
    hc = (http_code or "").strip()
    return hc.isdigit() and int(hc) > 0


# ------------------------------- 各检查项 -------------------------------


def check_docker_cli(cfg):
    """坑1: docker CLI 是否在 PATH（OSTree 布局下可能不在）"""
    in_path = shutil.which("docker") is not None
    candidates = cfg["docker_cli_path_candidates"]
    found_paths = [p for p in candidates if os.path.exists(p)]
    if in_path:
        return _ok("docker_cli", f"docker 在 PATH: {shutil.which('docker')}")
    if found_paths:
        p = found_paths[0]
        return _warn(
            "docker_cli",
            f"docker 不在默认 PATH，但存在于 {p}",
            f'sudo ln -sf {p} /usr/local/bin/docker && sudo usermod -aG docker "$USER"',
        )
    return _fail(
        "docker_cli",
        "未在任何候选路径找到 docker，可能未安装。",
        "请先按 openKylin 文档安装 docker.io / docker-ce。",
    )


def check_dockerd(cfg):
    """坑1 续: dockerd 实际路径"""
    candidates = cfg["dockerd_path_candidates"]
    found = [p for p in candidates if os.path.exists(p)]
    if found:
        is_standard = "/usr/bin/dockerd" in found
        detail = f"dockerd 实际路径: {found[0]}"
        if not is_standard:
            detail += "（非标准 /usr/bin 路径，OSTree 分层布局特征）"
        return (_ok if is_standard else _warn)("dockerd_path", detail, "")
    return _fail(
        "dockerd_path",
        "未找到 dockerd 候选路径。",
        "安装 docker 后通常位于 /var/opt/system/bin/dockerd（openKylin 3.0）。",
    )


def check_daemon_config(cfg):
    """坑2: --config-file 使 /etc/docker/daemon.json 失效"""
    code, out, err = run(
        "systemctl cat docker 2>/dev/null | grep -o -- '--config-file=[^ ]*' || true"
    )
    if code != 0 or not out:
        return _warn(
            "daemon_config",
            "无法读取 docker 服务定义（可能非 systemd 托管或无权限）。"
            "若你改过 /etc/docker/daemon.json 却未生效，请确认 dockerd 是否被 --config-file 覆盖。",
            "sudo systemctl cat docker | grep -- '--config-file='",
        )
    real_cfg = out.split("=", 1)[1].strip()
    etc_exists = os.path.exists("/etc/docker/daemon.json")
    detail = f"dockerd 通过 --config-file 指定配置路径: {real_cfg}"
    if etc_exists and real_cfg != "/etc/docker/daemon.json":
        return _warn(
            "daemon_config",
            detail + "；但 /etc/docker/daemon.json 也存在，改它不会生效。",
            f"请把配置写到 {real_cfg} 而非 /etc/docker/daemon.json。",
        )
    return _ok("daemon_config", detail)


def check_accelerator(cfg):
    """坑3: 镜像源 / 上游连通性"""
    results = []
    for src in cfg["mirror_sources"]:
        name, url = src["name"], src["url"]
        code, out, err = run(
            f'curl -s -o /dev/null -m 8 -w "%{{http_code}}" {url} 2>/dev/null',
            timeout=10,
        )
        http = (out or "").strip() or "000"
        reachable = _http_reachable(http)
        results.append({"name": name, "url": url, "http_code": http, "reachable": reachable})
    any_reachable = any(r["reachable"] for r in results)
    detail = "镜像源探测: " + "; ".join(
        f"{r['name']}={r['http_code']}" for r in results
    )
    if any_reachable:
        return _ok("accelerator", detail, "")
    return _fail(
        "accelerator",
        detail,
        "所有镜像源不可达，请检查网络/代理；国内可优先 docker.m.daocloud.io。",
    )


def check_ports(cfg):
    """坑5: 常见端口是否被占用（用于提前发现 compose 端口冲突）"""
    occupied = []
    for port in cfg["common_occupied_ports"]:
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.settimeout(0.3)
        try:
            s.connect(("127.0.0.1", port))
            occupied.append(port)
        except (ConnectionRefusedError, OSError):
            pass
        finally:
            s.close()
    if not occupied:
        return _ok("ports", "常见端口均空闲，compose 端口冲突风险低。", "")
    return _warn(
        "ports",
        f"已被占用端口: {occupied}",
        "compose 中避免硬编码这些端口；用动态扫描空闲端口后再写入环境变量。",
    )


def check_sudo_home():
    """坑6: 当前是否在 sudo 下且 $HOME 指向 /root（脚本路径风险）"""
    home = os.environ.get("HOME", "")
    sudo_user = os.environ.get("SUDO_USER", "")
    if sudo_user and home == "/root":
        return _warn(
            "sudo_home",
            f"当前为 sudo 环境，$HOME={home}，脚本里用 $HOME 会指向 /root。",
            'REAL_HOME=$(getent passwd "${SUDO_USER:-$USER}" | cut -d: -f6)',
        )
    detail = f"$HOME={home}" + (f"（用户 {sudo_user}）" if sudo_user else "")
    return _ok("sudo_home", detail, "")


def check_github_raw(cfg):
    """坑7: raw.githubusercontent 不可达 → 提示 jsDelivr 替代"""
    code, out, err = run(
        'curl -s -o /dev/null -m 8 -w "%{http_code}" '
        "https://raw.githubusercontent.com/openkylin/openkylin-skills/main/README.md "
        "2>/dev/null",
        timeout=10,
    )
    http = (out or "").strip() or "000"
    if _http_reachable(http):
        code_int = int(http)
        if code_int >= 400:
            detail = (
                f"raw.githubusercontent.com 服务可达（HTTP {http}：路径不存在或受限，"
                "但服务正常响应，网络通）。"
            )
        else:
            detail = f"raw.githubusercontent.com 可达 (HTTP {http})。"
        return _ok("github_raw", detail, "")
    alts = " | ".join(cfg["github_raw_alternatives"])
    return _warn(
        "github_raw",
        f"raw.githubusercontent.com 不可达 (HTTP {http})。",
        f"改用 jsDelivr 等替代源: {alts}",
    )


def check_bind_mount(project_dir=None):
    """坑4: bind mount 源文件缺失被静默建为空目录（需指定项目目录）"""
    if not project_dir or not os.path.isdir(project_dir):
        return _skip("bind_mount", "未指定 --project-dir，跳过 bind mount 检测。")

    phantoms = []
    proj = Path(project_dir)

    # 扫描 compose 文件中引用的 volumes/bind mounts
    compose_files = list(proj.glob("docker-compose*.yml")) + list(proj.glob("docker-compose*.yaml"))
    if not compose_files:
        return _skip("bind_mount", f"{project_dir} 下未找到 docker-compose*.y[am]l 文件。")

    for cf in compose_files:
        code, out, err = run(
            f'grep -ohP "(?:\\./)?(?:config|conf|data)/[^:]+(?=:)" "{cf}" 2>/dev/null | sort -u'
        )
        if code != 0 or not out:
            continue
        for rel_path in out.splitlines():
            target = (proj / rel_path).resolve()
            if target.is_dir() and not target.iterdir():
                phantoms.append(str(target))

    if not phantoms:
        return _ok("bind_mount", f"扫描 {len(compose_files)} 个 compose 文件，未发现假目录。", "")

    detail = f"发现 {len(phantoms)} 个疑似假目录（空目录，本应是文件）:\n  " + "\n  ".join(phantoms[:5])
    if len(phantoms) > 5:
        detail += f"\n  ... 共 {len(phantoms)} 个"
    fix_cmd = "sudo rm -rf <假目录路径> && 下载真实文件到该路径"
    return _warn("bind_mount", detail, fix_cmd)


def check_locale():
    """坑8: 中文 locale 导致 grep/sed 等工具匹配失败"""
    lang = os.environ.get("LANG", os.environ.get("LC_ALL", ""))
    lc_ctype = os.environ.get("LC_CTYPE", "")

    # 检测当前 locale 是否含 UTF-8 且非 C/POSIX
    has_utf8 = "UTF-8" in lang or "UTF-8" in lc_ctype
    is_c_locale = lang in ("C", "POSIX", "") or lc_ctype in ("C", "POSIX")

    if is_c_locale:
        return _warn(
            "locale",
            f"当前 locale 为 C/POSIX（LANG={lang}），中文 grep 可能失败。",
            'export LANG=C.UTF-8; export LC_ALL=C.UTF-8',
        )

    if "zh" in lang.lower() or "CN" in lang:
        # 中文 locale 下测试 grep 对中文是否正常
        code, out, err = run('echo "测试中文" | grep -q "中文" 2>&1 && echo OK || echo FAIL')
        if "FAIL" in out or code != 0:
            return _warn(
                "locale",
                f"当前 locale ({lang}) 下 grep 匹配中文失败。",
                'export LANG=C.UTF-8; export LC_ALL=C.UTF-8',
            )

    status_str = f"LANG={lang}"
    if lc_ctype:
        status_str += f", LC_CTYPE={lc_ctype}"
    return _ok("locale", f"Locale 正常: {status_str}", "")


def check_docker_group():
    """补充检测: 当前用户是否在 docker 组（避免每次都要 sudo）"""
    user = os.environ.get("SUDO_USER") or os.environ.get("USER", "") or os.getlogin()
    code, groups_out, _ = run(f"groups {user} 2>/dev/null || true")
    in_docker_group = "docker" in groups_out

    if in_docker_group:
        return _ok("docker_group", f"用户 '{user}' 已在 docker 组。", "")

    # 检查 docker 组是否存在
    code2, _, _ = run("getent group docker 2>/dev/null || true")
    group_exists = code2 == 0

    if group_exists:
        return _warn(
            "docker_group",
            f"用户 '{user}' 不在 docker 组（组已存在），每次 docker 命令需要 sudo。",
            f"sudo usermod -aG docker {user}  # 重新登录后生效",
        )
    return _warn(
        "docker_group",
        f"用户 '{user}' 不在 docker 组，且 docker 组不存在。",
        f"sudo groupadd docker && sudo usermod -aG docker {user}  # 重新登录后生效",
    )


def check_disk_space(min_gb=10):
    """补充检测: 磁盘空间是否足够部署容器栈"""
    for mount in ["/", "/home"]:
        code, out, err = run(f"df -BG {mount} 2>/dev/null | tail -1")
        if code != 0 or not out:
            continue
        parts = out.split()
        if len(parts) >= 4:
            avail_str = parts[3]  # e.g., "47G"
            try:
                avail_gb = int(avail_str.rstrip("G"))
            except ValueError:
                continue
            if avail_gb < min_gb:
                return _warn(
                    "disk_space",
                    f"{mount} 仅剩 {avail_gb} GB 可用空间（建议至少 {min_gb} GB）。",
                    f"清理大文件: du -h {mount} --max-depth=1 | sort -rh | head",
                )
    return _ok("disk_space", "磁盘空间充足（/ 和 /home 均 > 10GB）。", "")


# ------------------------------- 结果构造辅助 -------------------------------


def _ok(name, detail, fix=""):
    return {"name": name, "status": "pass", "detail": detail, "fix": fix}


def _warn(name, detail, fix=""):
    return {"name": name, "status": "warn", "detail": detail, "fix": fix}


def _fail(name, detail, fix=""):
    return {"name": name, "status": "fail", "detail": detail, "fix": fix}


def _skip(name, detail):
    return {"name": name, "status": "skip", "detail": detail, "fix": ""}


# ------------------------------- 注册表 -------------------------------

CHECKS = {
    "docker-cli": lambda c, **kw: check_docker_cli(c),
    "dockerd-path": lambda c, **kw: check_dockerd(c),
    "daemon-config": lambda c, **kw: check_daemon_config(c),
    "accelerator": lambda c, **kw: check_accelerator(c),
    "ports": lambda c, **kw: check_ports(c),
    "sudo-home": lambda c, **kw: check_sudo_home(),
    "github-raw": lambda c, **kw: check_github_raw(c),
    "bind-mount": lambda c, **kw: check_bind_mount(kw.get("project_dir")),
    "locale": lambda c, **kw: check_locale(),
    "docker-group": lambda c, **kw: check_docker_group(),
    "disk-space": lambda c, **kw: check_disk_space(c.get("disk_min_gb", DEFAULTS["disk_min_gb"])),
}

# 默认全量检查顺序（基础 7 项 + 增强 4 项）
DEFAULT_CHECK_ORDER = [
    "docker-cli", "dockerd-path", "daemon-config", "accelerator",
    "ports", "sudo-home", "github-raw",
    "bind-mount", "locale", "docker-group", "disk-space",
]


# ------------------------------- 报告格式化 -------------------------------

STATUS_ICONS = {"pass": "[PASS]", "warn": "[WARN]", "fail": "[FAIL]", "skip": "[SKIP]"}

COLORS = {
    "pass": "\033[42m\033[30m",   # green bg, black text
    "warn": "\033[43m\033[30m",   # yellow bg, black text
    "fail": "\033[41m\033[37m",   # red bg, white text
    "skip": "\033[90m",           # gray
    "reset": "\033[0m",
    "bold": "\033[1m",
    "dim": "\033[2m",
    "header": "\033[44m\033[37m",  # blue bg header
}


def color(status, text):
    """给文本加终端颜色（如果 stdout 是 TTY）"""
    if not sys.stdout.isatty():
        return text
    c = COLORS.get(status, COLORS["reset"])
    return f"{c}{text}{COLORS['reset']}"


def format_text_report(report):
    """生成人可读的彩色文本报告"""
    lines = []
    summary = report["summary"]

    # Header
    lines.append("")
    lines.append(color("header", f"  {report['tool']} v{report['version']}  "))
    lines.append(color("dim", f"  Host: {report['host']}  "))
    lines.append("")

    # Checks
    for item in report["checks"]:
        st = item["status"]
        icon = STATUS_ICONS.get(st, f"[{st.upper()}]")
        label = color(st, f"  {icon} {item['name']}")
        lines.append(label)
        # Detail (wrap long lines)
        detail = item["detail"]
        for dline in detail.split("\n"):
            lines.append(color("dim", f"       {dline}"))
        if item.get("fix"):
            lines.append(color("warn", f"       => {item['fix']}"))
        lines.append("")

    # Summary bar
    t, p, w, f, s = (
        summary["total"],
        summary["pass"],
        summary.get("warn", 0),
        summary.get("fail", 0),
        summary.get("skip", 0),
    )
    lines.append(color("bold", f"  Result: {t} checks | {p} PASS | {w} WARN | {f} FAIL | {s} SKIP  "))
    lines.append("")

    return "\n".join(lines)


def generate_fix_script(report, output_path):
    """根据报告中的 warn/fail 项生成修复脚本"""
    fixes = [item for item in report["checks"] if item["status"] in ("warn", "fail") and item.get("fix")]
    if not fixes:
        print("[INFO] 所有检查均通过，无需修复脚本。", file=sys.stderr)
        return False

    lines = [
        "#!/bin/bash",
        "# auto-generated by openkylin-deploy-doctor",
        "# 请先审阅每条命令，确认无误后执行: bash this_file.sh",
        "",
        "set -euo pipefail",
        "",
        f"# Generated from host: {report.get('host', 'unknown')}",
        f"# Tool: {report.get('tool', 'unknown')} v{report.get('version', '?')}",
        f"# Fixes: {len(fixes)} items",
        "",
    ]

    for i, item in enumerate(fixes, 1):
        lines.append(f"# --- Fix {i}: {item['name']} ({item['status'].upper()}) ---")
        lines.append(f"# Issue: {item['detail'].split(chr(10))[0]}")
        lines.append(item["fix"])
        lines.append("")

    script = "\n".join(lines)

    out = Path(output_path)
    with open(out, "w", encoding="utf-8") as f:
        f.write(script)
    out.chmod(0o755)
    print(f"[修复脚本已写入] {out}  ({len(fixes)} 条修复)", file=sys.stderr)
    return True


# ------------------------------- 主流程 -------------------------------


def main():
    ap = argparse.ArgumentParser(
        description="openKylin 部署体检医生 v1.1 — 诊断 & 修复脚本",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  %(prog)s                           全身体检（文本报告）
  %(prog)s --json report.json         JSON 报告落盘
  %(prog)s --text                     强制彩色文本输出
  %(prog)s --check accelerator        只测镜像源
  %(prog)s --generate-fix fix.sh      生成修复脚本
  %(prog)s --project-dir ./astron     指定 compose 项目目录（bind mount 检测）
        """,
    )
    ap.add_argument("--check", help=f"只跑某一类: {', '.join(CHECKS.keys())}")
    ap.add_argument("--json", metavar="FILE", help="将报告写入 JSON 文件")
    ap.add_argument("--text", action="store_true", help="强制输出彩色文本报告（默认无 --json 时也是文本）")
    ap.add_argument("--generate-fix", metavar="FILE", help="生成修复脚本到指定路径（不执行）")
    ap.add_argument("--project-dir", metavar="DIR", default=None, help="compose 项目目录（用于 bind mount 假目录检测）")
    args = ap.parse_args()

    cfg = load_config()

    keys = [args.check] if args.check else list(DEFAULT_CHECK_ORDER)
    if args.check and args.check not in CHECKS:
        print(f"[错误] 未知检查项: {args.check}\n可选: {', '.join(CHECKS.keys())}", file=sys.stderr)
        sys.exit(2)

    kw = {"project_dir": args.project_dir}
    items = [CHECKS[k](cfg, **kw) for k in keys]

    report = {
        "tool": "openkylin-deploy-doctor",
        "version": "1.1.1",
        "host": socket.gethostname(),
        "checks": items,
        "summary": {
            "total": len(items),
            "pass": sum(1 for i in items if i["status"] == "pass"),
            "warn": sum(1 for i in items if i["status"] == "warn"),
            "fail": sum(1 for i in items if i["status"] == "fail"),
            "skip": sum(1 for i in items if i["status"] == "skip"),
        },
    }

    # Output
    if args.json:
        json_str = json.dumps(report, ensure_ascii=False, indent=2)
        print(json_str)
        out_path = Path(args.json)
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(json_str)
        print(f"\n[报告已写入] {out_path}", file=sys.stderr)
    else:
        # Text mode (colored terminal output)
        print(format_text_report(report))

    # Generate fix script if requested
    if args.generate_fix:
        generate_fix_script(report, args.generate_fix)

    # Exit code: 0=all pass, 1=has warn/fail, 2=error
    rc = 0 if all(i["status"] in ("pass", "skip") for i in items) else 1
    sys.exit(rc)


if __name__ == "__main__":
    main()
