#!/usr/bin/env python3
"""为本机网络检查生成计划，或在 Linux 上执行只读诊断。"""

from __future__ import annotations

import argparse
import ipaddress
import json
import re
import sys
from dataclasses import asdict, dataclass
from typing import Optional


SKILL_NAME = "linux-network-diagnosis"
SCHEMA_VERSION = "0.2"


class SkillError(Exception):
    def __init__(self, code: str, message: str, exit_code: int = 2):
        super().__init__(message)
        self.code = code
        self.exit_code = exit_code


class ArgumentParser(argparse.ArgumentParser):
    def error(self, message):
        raise SkillError("E_INVALID_ARGUMENT", message)


@dataclass(frozen=True)
class Request:
    action: str = "plan"
    interface: Optional[str] = None
    target: Optional[str] = None
    active: bool = False
    timeout: int = 5


def normalize_target(value: str) -> str:
    if not isinstance(value, str) or not value or not value.isascii() or "%" in value:
        raise SkillError("E_INVALID_ARGUMENT", "target 只接受 ASCII 主机名或无 zone 后缀的 IP")
    try:
        return str(ipaddress.ip_address(value))
    except ValueError:
        pass
    hostname = value[:-1] if value.endswith(".") else value
    label_pattern = r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?"
    if (
        len(value) > 253
        or re.fullmatch(r"[0-9.]+", hostname)
        or not all(re.fullmatch(label_pattern, label) for label in hostname.split("."))
    ):
        raise SkillError("E_INVALID_ARGUMENT", "target 不是有效的 IP 或 ASCII 主机名，不能包含 URL、选项或命令")
    return value.lower()


def validate_request(request: Request) -> Request:
    if request.action not in ("plan", "diagnose"):
        raise SkillError("E_INVALID_ARGUMENT", "action 只支持 plan 或 diagnose")
    if type(request.active) is not bool:
        raise SkillError("E_INVALID_ARGUMENT", "active 必须是布尔值")
    if type(request.timeout) is not int or not 1 <= request.timeout <= 10:
        raise SkillError("E_INVALID_ARGUMENT", "timeout 必须是 1 到 10 的整数秒")
    if request.interface is not None and (
        not isinstance(request.interface, str)
        or not re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_.:-]{0,14}", request.interface)
    ):
        raise SkillError("E_INVALID_ARGUMENT", "interface 只接受 1 到 15 位 ASCII 接口名，不能以选项符号开头")
    target = None if request.target is None else normalize_target(request.target)
    if request.active and target is None:
        raise SkillError("E_INVALID_ARGUMENT", "主动探测必须通过 target 指定目标")
    if request.active and target is not None:
        try:
            address = ipaddress.ip_address(target)
        except ValueError:
            address = None
        if address is not None and address.version == 6 and address.is_link_local and not request.interface:
            raise SkillError("E_INVALID_ARGUMENT", "IPv6 链路本地目标需要显式指定 interface")
    return Request(request.action, request.interface, target, request.active, request.timeout)


def command(argv: list[str]) -> dict:
    return {"kind": "command", "argv": argv}


def check(check_id: str, candidates: list[dict], request: Request, *, active=False, reason=None) -> dict:
    return {
        "id": check_id,
        "status": "skipped" if reason else "planned",
        "active": active,
        "timeout_seconds": request.timeout,
        "candidates": candidates,
        "reason": reason,
        "evidence": [],
    }


def envelope(action: Optional[str] = None) -> dict:
    return {
        "schema_version": SCHEMA_VERSION,
        "skill": SKILL_NAME,
        "phase": "diagnostics",
        "execution_supported": sys.platform.startswith("linux"),
        "action": action,
        "status": "planned",
        "request": None,
        "checks": [],
        "diagnosis": {"status": "not_run", "findings": []},
        "errors": [],
    }


def build_plan(request: Request) -> dict:
    """仅构造数据，不查询本机工具、文件、网络或权限。"""
    dev = ["dev", request.interface] if request.interface else []
    interface_arg = [request.interface] if request.interface else []
    checks = [
        check("link", [command(["ip", "-j", "link", "show", *dev])], request),
        check("addresses", [command(["ip", "-j", "address", "show", *dev])], request),
        check("routes_ipv4", [command(["ip", "-j", "-4", "route", "show", "table", "all", *dev])], request),
        check("routes_ipv6", [command(["ip", "-j", "-6", "route", "show", "table", "all", *dev])], request),
        check("dns_configuration", [
            command(["resolvectl", "dns", *interface_arg]),
            command(["nmcli", "--terse", "--escape", "yes", "--fields", "GENERAL.DEVICE,IP4.DNS,IP6.DNS", "device", "show", *interface_arg]),
            {"kind": "file", "path": "/etc/resolv.conf", "scope": "system"},
        ], request),
    ]
    skip_reason = "未启用 active，不进行目标解析或发包" if not request.active else None
    address = None
    if request.target is not None:
        try:
            address = ipaddress.ip_address(request.target)
        except ValueError:
            pass
    resolution_reason = skip_reason
    if request.active and address is not None:
        resolution_reason = "目标是 IP，无需主机名解析"
    resolver = [command(["getent", "ahosts", request.target])] if request.active and address is None else []
    checks.append(check("name_resolution", resolver, request, active=True, reason=resolution_reason))
    ping = []
    if request.active:
        family = ["-6"] if address is not None and address.version == 6 else []
        bind_interface = ["-I", request.interface] if request.interface else []
        ping = [command([
            "ping", "-n", *family, "-c", "1", "-W", str(request.timeout),
            "-w", str(request.timeout), *bind_interface, request.target,
        ])]
    checks.append(check("icmp", ping, request, active=True, reason=skip_reason))
    report = envelope(request.action)
    report["request"] = asdict(request)
    report["checks"] = checks
    return report


def collect(plan: dict) -> dict:
    if not sys.platform.startswith("linux"):
        raise SkillError("E_UNSUPPORTED_PLATFORM", "diagnose 需要在 Linux 本机运行", 3)
    from collector import execute
    return execute(plan)


def handle_request(request: Request) -> dict:
    validated = validate_request(request)
    plan = build_plan(validated)
    if validated.action == "diagnose":
        return collect(plan)
    return plan


def create_parser() -> ArgumentParser:
    parser = ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("action", choices=("plan", "diagnose"), nargs="?", default="plan")
    parser.add_argument("--interface", help="指定网络接口，例如 eth0")
    parser.add_argument("--target", help="指定 ASCII 主机名、IPv4 或 IPv6")
    parser.add_argument("--active", action="store_true", help="将目标解析和一次 ICMP 探测加入计划")
    parser.add_argument("--timeout", type=int, default=5, help="每项检查的时间预算，1 到 10 秒")
    return parser


def main(argv=None) -> int:
    try:
        args = create_parser().parse_args(argv)
        report = handle_request(Request(**vars(args)))
        exit_code = 0
    except SkillError as error:
        report = envelope()
        report["status"] = "error"
        report["errors"] = [{"code": error.code, "message": str(error)}]
        exit_code = error.exit_code
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
