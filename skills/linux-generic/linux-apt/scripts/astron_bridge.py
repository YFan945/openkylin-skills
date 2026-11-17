#!/usr/bin/env python3
# SPDX-License-Identifier: MulanPSL-2.0
"""Astron Agent → openKylin 本机执行桥（只允许白名单动作，标准库实现）。

Astron 工作流里的「智能体」节点把本服务注册为 HTTP 工具，POST 调用后由
本机 subprocess 执行技能脚本 scripts/main.py，并把真实输出原样返回。
环境变量：
  BRIDGE_TOKEN   必填，≥32 字符；请求头 Authorization: Bearer <token>
  BRIDGE_HOST    监听地址，默认 0.0.0.0
  BRIDGE_PORT    监听端口，默认 18766
  BRIDGE_ROOTS   (仅打包技能) 允许的源码根目录，冒号分隔，默认 /tmp/okt
"""
import hmac
import json
import os
import subprocess
import sys
import threading
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

SKILL = "linux-apt"
VERSION = "1.0.1"
MAIN = Path(__file__).resolve().with_name("main.py")
TOKEN = os.environ.get("BRIDGE_TOKEN", "")
LOCK = threading.Lock()
MAX_OUT = 12000
import re
PKG_RE = re.compile(r"^[a-z0-9][a-z0-9.+-]{0,99}$")


def build_cmd(action, body):
    """返回要执行的参数列表；只允许只读 / 模拟动作。"""
    if action == "health":
        cmd = ["health", "--json"]
        if body.get("no_update", True):
            cmd.append("--no-update")
        return cmd, 180
    if action == "list-upgradable":
        return ["list-upgradable", "--json"], 60
    if action in ("search", "show"):
        pkg = str(body.get("package", "")).strip()
        if not PKG_RE.match(pkg):
            raise ValueError("package 参数非法")
        return ([action, pkg, "--json"] + (["--limit", "20"] if action == "search" else [])), 60
    if action == "simulate":
        op = str(body.get("op", "install"))
        if op not in ("install", "remove", "upgrade", "autoremove", "fix"):
            raise ValueError("op 参数非法")
        pkgs = [p for p in str(body.get("package", "")).split() if p]
        if any(not PKG_RE.match(p) for p in pkgs) or len(pkgs) > 10:
            raise ValueError("package 参数非法")
        return ["simulate", op] + pkgs + ["--json"], 120
    raise ValueError("不支持的动作：%s（允许 health/list-upgradable/search/show/simulate）" % action)


def run(action, body):
    args, timeout = build_cmd(action, body)
    started = datetime.now().isoformat(timespec="seconds")
    proc = subprocess.run([sys.executable, str(MAIN)] + args, capture_output=True,
                          text=True, timeout=timeout, cwd=str(MAIN.parent))
    out = (proc.stdout or "") + (("\n[stderr]\n" + proc.stderr) if proc.stderr.strip() else "")
    host = os.uname()
    return {
        "skill": SKILL, "action": action, "exit_code": proc.returncode,
        "host": "%s %s %s" % (host.nodename, host.release, host.machine),
        "started_at": started, "command": "python3 scripts/main.py " + " ".join(args),
        "output": out[:MAX_OUT] + ("\n…(已截断)" if len(out) > MAX_OUT else ""),
    }


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *a):
        sys.stderr.write("%s %s\n" % (self.address_string(), fmt % a))

    def reply(self, code, data):
        raw = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self):
        if self.path == "/health":
            return self.reply(200, {"service": SKILL + "-bridge", "version": VERSION})
        self.reply(404, {"error": "not_found"})

    def do_POST(self):
        if not self.path.startswith("/run"):
            return self.reply(404, {"error": "not_found"})
        if not hmac.compare_digest(self.headers.get("Authorization", ""), "Bearer " + TOKEN):
            return self.reply(401, {"error": "unauthorized"})
        try:
            n = int(self.headers.get("Content-Length", "0"))
            if n < 0 or n > 4096:
                return self.reply(413, {"error": "too_large"})
            body = json.loads(self.rfile.read(n) or b"{}")
            if not isinstance(body, dict):
                raise ValueError("body 必须是 JSON 对象")
            action = str(body.get("action", "")).strip() or self.path[len("/run/"):]
        except (ValueError, json.JSONDecodeError) as e:
            return self.reply(400, {"error": str(e)})
        if not LOCK.acquire(blocking=False):
            return self.reply(409, {"error": "busy"})
        try:
            return self.reply(200, run(action, body))
        except ValueError as e:
            return self.reply(400, {"error": str(e)})
        except subprocess.TimeoutExpired:
            return self.reply(504, {"error": "timeout"})
        finally:
            LOCK.release()


if __name__ == "__main__":
    if len(TOKEN) < 32:
        raise SystemExit("请设置 BRIDGE_TOKEN（≥32 字符）")
    addr = (os.environ.get("BRIDGE_HOST", "0.0.0.0"), int(os.environ.get("BRIDGE_PORT", "18766")))
    print("%s bridge listening on %s:%s" % (SKILL, *addr), flush=True)
    ThreadingHTTPServer(addr, Handler).serve_forever()
