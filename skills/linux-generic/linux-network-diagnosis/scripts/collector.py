"""执行由本地规划器生成的检查，并返回每项检查的证据。"""

import ipaddress
import json
import os
import re
import selectors
import signal
import subprocess
import time
from datetime import datetime, timezone


MAX_BYTES = 256 * 1024
TOTAL_SECONDS = 30


class ProbeError(Exception):
    def __init__(self, kind):
        super().__init__(kind)
        self.kind = kind


def remaining(deadline):
    seconds = deadline - time.monotonic()
    if seconds <= 0:
        raise ProbeError("timeout")
    return seconds


def run(candidate, deadline):
    # 文件后端也通过同一个受限读取器，避免特殊文件或阻塞读取绕过超时。
    argv = candidate["argv"] if candidate["kind"] == "command" else ["cat", "/etc/resolv.conf"]
    remaining(deadline)
    with subprocess.Popen(
        argv, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        start_new_session=True, env={"LC_ALL": "C", "PATH": "/usr/sbin:/usr/bin:/sbin:/bin",
                                     "SYSTEMD_COLORS": "0", "SYSTEMD_PAGER": "cat"},
    ) as proc:
        streams = [bytearray(), bytearray()]
        size = 0
        try:
            with selectors.DefaultSelector() as poll:
                poll.register(proc.stdout, selectors.EVENT_READ, 0)
                poll.register(proc.stderr, selectors.EVENT_READ, 1)
                while poll.get_map():
                    for key, _ in poll.select(remaining(deadline)):
                        chunk = os.read(key.fd, 16384)
                        if not chunk:
                            poll.unregister(key.fileobj)
                            continue
                        size += len(chunk)
                        if size > MAX_BYTES:
                            raise ProbeError("output_limit")
                        streams[key.data].extend(chunk)
            code = proc.wait(timeout=remaining(deadline))
        except BaseException:
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            raise
    return code, streams[0].decode("utf-8", "replace"), streams[1].decode("utf-8", "replace")


def ip_rows(output):
    data = json.loads(output)
    if not isinstance(data, list) or not all(isinstance(row, dict) for row in data):
        raise ValueError("invalid ip JSON")
    return data


def link_result(rows, interface):
    observations = []
    for row in rows:
        name, flags = row["ifname"], row["flags"]
        if not isinstance(flags, list) or not isinstance(name, str):
            raise ValueError("invalid link")
        if not interface and "LOOPBACK" in flags:
            continue
        state = row.get("operstate", "UNKNOWN")
        up = "UP" in flags and "NO-CARRIER" not in flags and state not in ("DOWN", "LOWERLAYERDOWN")
        observations.append({"interface": name, "operstate": state, "enabled": "UP" in flags,
                             "has_carrier": "LOWER_UP" in flags, "available": up})
    if not observations or not any(row["available"] for row in observations):
        return "warning", "所查范围未发现已启用且具有可用链路线索的接口，检查网卡开关和连接。", observations
    if not any(row["available"] and (row["operstate"] == "UP" or row["has_carrier"]) for row in observations):
        return "unknown", "接口已启用，内核尚未报告明确的链路状态。", observations
    return "ok", "已观察到启用的网络接口。", observations


def address_result(rows, interface):
    values = []
    for row in rows:
        name = row["ifname"]
        if not interface and ("LOOPBACK" in row.get("flags", []) or name == "lo"):
            continue
        for item in row["addr_info"]:
            addr = ipaddress.ip_address(item["local"])
            usable = not (addr.is_unspecified or addr.is_loopback or addr.is_link_local
                          or item.get("tentative") or item.get("dadfailed"))
            values.append({"interface": name, "address": str(addr), "scope": item["scope"],
                           "usable_beyond_link": usable})
    if any(v["usable_beyond_link"] for v in values):
        return "ok", "已观察到可用于链路以外通信的地址。", values
    return "warning", "所查范围未观察到链路以外可用的地址，可核对地址分配。", values


def route_result(rows):
    defaults = []
    for row in rows:
        if row["dst"] not in ("default", "0.0.0.0/0", "::/0") or row.get("type", "unicast") != "unicast":
            continue
        if row.get("linkdown") or "linkdown" in row.get("flags", []):
            continue
        entry = {k: row[k] for k in ("dev", "gateway", "table", "metric", "nhid") if k in row}
        if "nexthops" in row:
            entry["nexthops"] = [{k: hop[k] for k in ("dev", "gateway", "weight") if k in hop}
                                 for hop in row["nexthops"]]
        defaults.append(entry)
    return "ok", "已读取该地址族的路由表。", {"route_count": len(rows), "default_routes": defaults}


def dns_result(source, output):
    servers = []
    scope = "system"
    for line in output.splitlines():
        line = line.strip()
        if source == "resolvectl":
            match = re.fullmatch(r"(Global|Link \d+ \((.+)\)):\s*(.*)", line)
            if not match:
                continue
            scope = match[2] or "system"
            tokens = match[3].split()
        elif source == "nmcli":
            key, _, value = line.partition(":")
            if key == "GENERAL.DEVICE":
                scope = value
            if not re.fullmatch(r"IP[46]\.DNS(?:\[\d+\])?", key):
                continue
            tokens = [value.replace("\\:", ":")]
        else:
            fields = line.split()
            if len(fields) < 2 or fields[0] != "nameserver":
                continue
            tokens = fields[1:2]
        for token in tokens:
            try:
                addr = ipaddress.ip_address(token.split("#")[0])
            except ValueError:
                continue
            servers.append({"scope": scope, "address": str(addr)})
    if not servers:
        raise ValueError("no recognisable nameservers")
    return "ok", "已读取解析器配置，地址可能指向本机转发器。", servers


def interpret(item, source, code, output, error, interface):
    key = item["id"]
    if code:
        if "permission denied" in error.lower() or "operation not permitted" in error.lower():
            raise ProbeError("permission_denied")
        if source == "ip" and interface and ("does not exist" in error or "Cannot find device" in error):
            raise ProbeError("interface_not_found")
        if key == "name_resolution" and code == 2:
            return "warning", "系统名称解析未返回目标地址，可核对目标名称和解析配置。", {}
        if key == "icmp" and code == 1:
            return "warning", "指定目标未返回 ICMP 回应，目标或链路可能过滤 ICMP。", {}
        raise ProbeError("command_failed")
    if key == "link":
        return link_result(ip_rows(output), interface)
    if key == "addresses":
        return address_result(ip_rows(output), interface)
    if key.startswith("routes_"):
        return route_result(ip_rows(output))
    if key == "dns_configuration":
        return dns_result(source, output)
    if key == "name_resolution":
        addresses = sorted({str(ipaddress.ip_address(line.split()[0])) for line in output.splitlines() if line.strip()})
        if not addresses:
            raise ValueError("empty NSS output")
        return "ok", "系统名称解析返回目标地址，来源可包括 hosts 和缓存。", addresses
    if key == "icmp":
        return "ok", "指定目标返回了 ICMP 回应。", {"reply": True}
    raise ValueError("unknown check")


def observe(item, interface, deadline, runner):
    for candidate in item["candidates"]:
        source = candidate["path"] if candidate["kind"] == "file" else candidate["argv"][0]
        event = {"source": source, "time": datetime.now(timezone.utc).isoformat(), "exit_code": None}
        item["evidence"].append(event)
        try:
            remaining(deadline)
            code, output, error = runner(candidate, deadline)
            event["exit_code"] = code
            status, reason, data = interpret(item, source, code, output, error, interface)
            item.update(status=status, reason=reason)
            event["data"] = data
            return
        except FileNotFoundError:
            kind = "unavailable"
        except PermissionError:
            kind = "permission_denied"
        except ProbeError as exc:
            kind = exc.kind
        except subprocess.TimeoutExpired:
            kind = "timeout"
        except (ValueError, TypeError, KeyError, AttributeError, RecursionError):
            kind = "invalid_output"
        except OSError:
            kind = "io_error"
        event["error"] = kind
        if kind == "timeout":
            break
    reason = "无法取得有效观测，详见 evidence 中的来源与错误。"
    if item["evidence"][-1].get("error") == "interface_not_found":
        reason = "内核未找到指定接口，请核对接口名称。"
    item.update(status="unknown", reason=reason)


def execute(plan, runner=run):
    end = time.monotonic() + TOTAL_SECONDS
    checks = {item["id"]: item for item in plan["checks"]}
    for key, item in checks.items():
        if item["status"] == "skipped":
            continue
        if key == "icmp" and checks["name_resolution"]["status"] in ("warning", "unknown"):
            item.update(status="skipped", reason="目标名称未解析，跳过依赖该名称的 ICMP 检查。")
            continue
        if time.monotonic() >= end:
            item.update(status="unknown", reason="本轮诊断时间已用完。")
            continue
        deadline = min(end, time.monotonic() + item["timeout_seconds"])
        observe(item, plan["request"]["interface"], deadline, runner)

    findings = [{"checks": [key], "status": item["status"], "message": item["reason"]}
                for key, item in checks.items() if item["status"] in ("warning", "unknown")]
    routes = [checks["routes_ipv4"], checks["routes_ipv6"]]
    if all(r["status"] == "ok" and not r["evidence"][-1]["data"]["default_routes"] for r in routes):
        findings.append({"checks": ["routes_ipv4", "routes_ipv6"], "status": "warning",
                         "message": "所查范围未观察到 IPv4 或 IPv6 默认路由，具体目的地仍可能匹配专用路由。"})
    status = "observed"
    if any(f["status"] == "warning" for f in findings):
        status = "attention"
    elif findings:
        status = "unknown"
    plan["status"] = "completed"
    plan["diagnosis"] = {"status": status, "findings": findings}
    return plan
