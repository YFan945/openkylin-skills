#!/usr/bin/env python3
# SPDX-License-Identifier: MulanPSL-2.0
"""openKylin/Linux systemd 底层只读采集与受控执行模块。

特性：
  - 全部通过参数数组 (shell=False) 调用 systemctl，绝不拼接 shell 字符串。
  - 始终传递 --no-pager 与 --no-ask-password，禁止 Polkit 交互弹窗卡死或静默提权。
  - 使用 systemctl show 机器可读属性做状态采集、TOCTOU 漂移快照与执行后回读。
  - list 子命令优先使用 systemd 250+ (openKylin 2.0/3.0) 的 --output=json，
    旧版 systemd 自动回退到 --plain --no-legend 解析。
  - 自动针对非交互环境探测当前 UID 的 /run/user/<uid>/bus（仅限当前 UID，不越权）。
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import selectors
import shutil
import signal
import subprocess
import sys
import time
from typing import Any, Optional

from plan_confirm import sanitize_text


DEFAULT_MAX_OUTPUT_BYTES = 256 * 1024
SAFE_PATH = "/usr/sbin:/usr/bin:/sbin:/bin"

SHOW_PROPERTIES = (
    "Id",
    "Names",
    "Description",
    "LoadState",
    "ActiveState",
    "SubState",
    "UnitFileState",
    "MainPID",
    "ExecMainCode",
    "ExecMainStatus",
    "InvocationID",
    "NRestarts",
    "NeedDaemonReload",
    "FragmentPath",
    "ActiveEnterTimestamp",
    "ActiveEnterTimestampMonotonic",
    "Result",
    "MemoryCurrent",
    "CanReload",
    "Type",
    "RemainAfterExit",
)

# 执行前 TOCTOU 状态漂移核验字段
DRIFT_SNAPSHOT_FIELDS = (
    "load_state",
    "active_state",
    "sub_state",
    "main_pid",
    "invocation_id",
    "fragment_path",
    "need_daemon_reload",
)

_PERMISSION_PATTERNS = re.compile(
    r"Access denied|Interactive authentication required|Authentication is required|"
    r"Permission denied|Operation not permitted|Polkit",
    re.IGNORECASE,
)
_USER_BUS_PATTERNS = re.compile(
    r"Failed to connect to bus|DBUS_SESSION_BUS_ADDRESS|XDG_RUNTIME_DIR|"
    r"No medium found|Connection refused",
    re.IGNORECASE,
)
_SYSTEM_BUS_PATTERNS = re.compile(
    r"System has not been booted with systemd|Failed to connect to system scope bus|"
    r"Failed to get D-Bus connection",
    re.IGNORECASE,
)
_NOT_FOUND_PATTERNS = re.compile(
    r"Unit .+ could not be found|Unit .+ not found|not-found",
    re.IGNORECASE,
)


class SystemdOpError(Exception):
    """底层 systemd 命令执行与解析异常。"""

    def __init__(
        self,
        code: str,
        message: str,
        exit_code: int = 1,
        evidence: Optional[dict[str, Any]] = None,
    ):
        super().__init__(message)
        self.code = code
        self.exit_code = exit_code
        self.evidence = evidence or {}


@dataclass(frozen=True)
class CommandResult:
    argv: list[str]
    returncode: Optional[int]
    stdout: str
    stderr: str
    duration_ms: int
    timed_out: bool = False
    output_limited: bool = False
    bus_env_note: Optional[str] = None


def _utc_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def build_systemctl_env(scope: str) -> tuple[dict[str, str], Optional[str]]:
    """构造干净且确定性的 systemctl 子进程环境变量。"""
    env = {
        "LC_ALL": "C",
        "LANG": "C",
        "LANGUAGE": "C",
        "SYSTEMD_COLORS": "0",
        "SYSTEMD_PAGER": "cat",
        "PATH": SAFE_PATH,
    }
    note: Optional[str] = None
    if scope == "user":
        xdg = os.environ.get("XDG_RUNTIME_DIR")
        dbus = os.environ.get("DBUS_SESSION_BUS_ADDRESS")
        if xdg:
            env["XDG_RUNTIME_DIR"] = xdg
        if dbus:
            env["DBUS_SESSION_BUS_ADDRESS"] = dbus
        if (not xdg or not dbus) and hasattr(os, "getuid"):
            uid = os.getuid()
            runtime_dir = Path(f"/run/user/{uid}")
            bus_sock = runtime_dir / "bus"
            if not xdg and runtime_dir.is_dir():
                env["XDG_RUNTIME_DIR"] = str(runtime_dir)
                note = f"auto_detected_xdg_runtime_dir_uid_{uid}"
            if not dbus and bus_sock.exists():
                env["DBUS_SESSION_BUS_ADDRESS"] = f"unix:path={bus_sock}"
                note = f"auto_detected_user_bus_uid_{uid}"
    return env, note


def scope_flags(scope: str) -> list[str]:
    return ["--user"] if scope == "user" else ["--system"]


def run_command(
    argv: list[str],
    *,
    scope: str = "user",
    timeout: int = 10,
    max_bytes: int = DEFAULT_MAX_OUTPUT_BYTES,
) -> CommandResult:
    """以 shell=False、严格超时与输出字节上限执行外部命令。"""
    env, note = build_systemctl_env(scope)
    start = time.monotonic()
    deadline = start + timeout

    popen_kwargs: dict[str, Any] = {
        "stdin": subprocess.DEVNULL,
        "stdout": subprocess.PIPE,
        "stderr": subprocess.PIPE,
        "env": env,
    }
    if os.name == "posix":
        popen_kwargs["start_new_session"] = True

    try:
        proc = subprocess.Popen(argv, **popen_kwargs)
    except FileNotFoundError as exc:
        raise SystemdOpError(
            "E_TOOL_UNAVAILABLE",
            f"缺少必要系统命令: {argv[0]}",
            exit_code=3,
            evidence={"argv": argv, "time": _utc_iso()},
        ) from exc
    except OSError as exc:
        raise SystemdOpError(
            "E_COMMAND_FAILED",
            f"启动命令失败: {sanitize_text(str(exc))}",
            exit_code=1,
            evidence={"argv": argv, "time": _utc_iso()},
        ) from exc

    streams = [bytearray(), bytearray()]
    total_size = 0
    timed_out = False
    output_limited = False

    def _terminate_proc() -> None:
        try:
            if os.name == "posix":
                os.killpg(proc.pid, signal.SIGKILL)
            else:
                proc.kill()
        except (ProcessLookupError, PermissionError, OSError):
            try:
                proc.kill()
            except OSError:
                pass
        try:
            proc.wait(timeout=2)
        except Exception:
            pass

    try:
        if os.name == "posix":
            with selectors.DefaultSelector() as poll:
                assert proc.stdout is not None and proc.stderr is not None
                poll.register(proc.stdout, selectors.EVENT_READ, 0)
                poll.register(proc.stderr, selectors.EVENT_READ, 1)
                while poll.get_map():
                    rem = deadline - time.monotonic()
                    if rem <= 0:
                        timed_out = True
                        break
                    events = poll.select(rem)
                    if not events:
                        timed_out = True
                        break
                    for key, _ in events:
                        chunk = os.read(key.fd, 16384)
                        if not chunk:
                            poll.unregister(key.fileobj)
                            continue
                        total_size += len(chunk)
                        if total_size > max_bytes:
                            output_limited = True
                            break
                        streams[key.data].extend(chunk)
                    if output_limited:
                        break
            if timed_out or output_limited:
                _terminate_proc()
                code = None
            else:
                rem = max(0.05, deadline - time.monotonic())
                try:
                    code = proc.wait(timeout=rem)
                except subprocess.TimeoutExpired:
                    timed_out = True
                    _terminate_proc()
                    code = None
        else:
            # Windows 仅用于单测/模拟场景，走 communicate 超时兜底
            try:
                out_b, err_b = proc.communicate(timeout=timeout)
                if len(out_b) + len(err_b) > max_bytes:
                    output_limited = True
                else:
                    streams[0].extend(out_b)
                    streams[1].extend(err_b)
                code = proc.returncode
            except subprocess.TimeoutExpired:
                timed_out = True
                _terminate_proc()
                code = None
    finally:
        if proc.stdout:
            proc.stdout.close()
        if proc.stderr:
            proc.stderr.close()

    duration_ms = int((time.monotonic() - start) * 1000)
    return CommandResult(
        argv=argv,
        returncode=code,
        stdout=streams[0].decode("utf-8", "replace"),
        stderr=streams[1].decode("utf-8", "replace"),
        duration_ms=duration_ms,
        timed_out=timed_out,
        output_limited=output_limited,
        bus_env_note=note,
    )


def _make_evidence(check_name: str, res: CommandResult, outcome: str) -> dict[str, Any]:
    ev: dict[str, Any] = {
        "check": check_name,
        "command": res.argv,
        "exit_code": res.returncode,
        "duration_ms": res.duration_ms,
        "outcome": outcome,
        "time": _utc_iso(),
    }
    if res.bus_env_note:
        ev["bus_env_note"] = res.bus_env_note
    if res.stderr.strip():
        ev["stderr_summary"] = sanitize_text(res.stderr.strip(), max_len=240)
    return ev


def _format_byte_limit(max_bytes: int) -> str:
    if max_bytes >= 1024 and max_bytes % 1024 == 0:
        return f"{max_bytes // 1024} KiB"
    return f"{max_bytes} B"


def classify_systemctl_failure(
    res: CommandResult,
    scope: str,
    *,
    max_bytes: int = DEFAULT_MAX_OUTPUT_BYTES,
) -> SystemdOpError:
    """将 systemctl 失败归类为稳定错误码与可操作提示。"""
    if res.timed_out:
        return SystemdOpError(
            "E_TIMEOUT",
            "systemctl 命令执行超时，服务可能正处于阻塞或总线无响应状态",
            exit_code=1,
            evidence=_make_evidence("systemctl", res, "timeout"),
        )
    if res.output_limited:
        return SystemdOpError(
            "E_OUTPUT_LIMIT",
            f"systemctl 输出超过安全字节上限（{_format_byte_limit(max_bytes)}），已中止并丢弃不完整数据",
            exit_code=1,
            evidence=_make_evidence("systemctl", res, "output_limit"),
        )
    err_text = res.stderr.strip() or res.stdout.strip()
    sanitized_err = sanitize_text(err_text, max_len=240)

    if _PERMISSION_PATTERNS.search(err_text):
        return SystemdOpError(
            "E_PERMISSION_DENIED",
            f"权限不足或需要 Polkit 认证（已启用 --no-ask-password，绝不静默提权）：{sanitized_err}",
            exit_code=5,
            evidence=_make_evidence("systemctl", res, "permission_denied"),
        )
    if scope == "user" and _USER_BUS_PATTERNS.search(err_text):
        return SystemdOpError(
            "E_USER_BUS_UNAVAILABLE",
            f"无法连接 systemd 用户总线（请确认当前用户会话已激活或已开启 loginctl linger，且 XDG_RUNTIME_DIR 可访问）：{sanitized_err}",
            exit_code=1,
            evidence=_make_evidence("systemctl", res, "bus_unavailable"),
        )
    if _SYSTEM_BUS_PATTERNS.search(err_text):
        return SystemdOpError(
            "E_SYSTEMD_UNAVAILABLE",
            f"当前环境未由 systemd 引导或系统总线不可用：{sanitized_err}",
            exit_code=1,
            evidence=_make_evidence("systemctl", res, "systemd_unavailable"),
        )
    if _NOT_FOUND_PATTERNS.search(err_text):
        return SystemdOpError(
            "E_UNIT_NOT_FOUND",
            f"目标服务单元不存在：{sanitized_err}",
            exit_code=1,
            evidence=_make_evidence("systemctl", res, "unit_not_found"),
        )
    return SystemdOpError(
        "E_COMMAND_FAILED",
        f"systemctl 返回非零退出码 ({res.returncode})：{sanitized_err or '无详细错误输出'}",
        exit_code=1,
        evidence=_make_evidence("systemctl", res, "command_failed"),
    )


def parse_show_output(stdout: str) -> dict[str, Any]:
    """解析 `systemctl show` 的 Key=Value 机器可读输出。"""
    raw: dict[str, str] = {}
    for line in stdout.splitlines():
        if "=" not in line:
            continue
        key, value = line.split("=", 1)
        raw[key.strip()] = value.strip()

    if not raw or ("Id" not in raw and "LoadState" not in raw and "ActiveState" not in raw):
        raise SystemdOpError(
            "E_INVALID_OUTPUT",
            "systemctl show 输出缺少关键状态属性，无法可靠解析",
            exit_code=1,
        )

    def _to_int(val: Optional[str]) -> Optional[int]:
        if val is None or val in ("", "[not set]", "infinity", "18446744073709551615"):
            return None
        try:
            return int(val)
        except ValueError:
            return None

    raw_names = [n for n in raw.get("Names", "").split() if n]
    unit_id = raw.get("Id") or ""
    if unit_id and unit_id not in raw_names:
        raw_names.insert(0, unit_id)

    return {
        "unit": unit_id,
        "names": raw_names,
        "description": sanitize_text(raw.get("Description", ""), max_len=200),
        "load_state": raw.get("LoadState", "unknown"),
        "active_state": raw.get("ActiveState", "unknown"),
        "sub_state": raw.get("SubState", "unknown"),
        "unit_file_state": raw.get("UnitFileState") or "unknown",
        "main_pid": _to_int(raw.get("MainPID")) or 0,
        "exec_main_code": _to_int(raw.get("ExecMainCode")),
        "exec_main_status": _to_int(raw.get("ExecMainStatus")),
        "invocation_id": raw.get("InvocationID", ""),
        "n_restarts": _to_int(raw.get("NRestarts")) or 0,
        "need_daemon_reload": raw.get("NeedDaemonReload", "no") == "yes",
        "fragment_path": raw.get("FragmentPath", ""),
        "active_enter_timestamp": raw.get("ActiveEnterTimestamp", ""),
        "active_enter_monotonic": _to_int(raw.get("ActiveEnterTimestampMonotonic")) or 0,
        "result": raw.get("Result", ""),
        "memory_current_bytes": _to_int(raw.get("MemoryCurrent")),
        "can_reload": raw.get("CanReload", "no") == "yes",
        "service_type": raw.get("Type") or "unknown",
        "remain_after_exit": raw.get("RemainAfterExit", "no") == "yes",
    }


def extract_drift_snapshot(unit_info: dict[str, Any]) -> dict[str, Any]:
    """提取用于 TOCTOU 状态漂移核验的精简快照。"""
    return {field: unit_info.get(field) for field in DRIFT_SNAPSHOT_FIELDS}


def query_unit_status(
    unit: str,
    scope: str = "user",
    *,
    timeout: int = 10,
    max_bytes: int = DEFAULT_MAX_OUTPUT_BYTES,
    runner=run_command,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """通过 `systemctl show` 只读查询单个 .service 单元的机器可读状态。"""
    prop_arg = ",".join(SHOW_PROPERTIES)
    argv = [
        "systemctl",
        *scope_flags(scope),
        "show",
        "--no-pager",
        f"--property={prop_arg}",
        "--",
        unit,
    ]
    res = runner(argv, scope=scope, timeout=timeout, max_bytes=max_bytes)
    if res.timed_out or res.output_limited or res.returncode != 0:
        raise classify_systemctl_failure(res, scope, max_bytes=max_bytes)
    parsed = parse_show_output(res.stdout)
    if not parsed["unit"]:
        parsed["unit"] = unit
    evidence = _make_evidence("systemctl_show", res, "ok")
    return parsed, evidence


def diagnose_unit_status(info: dict[str, Any], scope: str) -> dict[str, Any]:
    """根据机器可读属性给出诚实、基于证据的诊断发现（不臆测根因）。"""
    findings: list[dict[str, Any]] = []
    unit = info["unit"]
    load_state = info["load_state"]
    active_state = info["active_state"]
    sub_state = info["sub_state"]

    if load_state == "not-found":
        findings.append({
            "severity": "warning",
            "code": "UNIT_NOT_FOUND",
            "message": f"在 {scope} 作用域中未找到服务 {unit}（LoadState=not-found），请确认服务名和作用域（user/system）是否正确。",
        })
    elif load_state == "masked":
        findings.append({
            "severity": "warning",
            "code": "UNIT_MASKED",
            "message": f"服务 {unit} 已被屏蔽（LoadState=masked），无法直接启动，需管理员评估后手动处理。",
        })
    elif load_state == "bad-setting":
        findings.append({
            "severity": "warning",
            "code": "UNIT_BAD_SETTING",
            "message": f"服务 {unit} 的单元文件存在配置错误（LoadState=bad-setting）。",
        })

    if active_state == "failed":
        result = info.get("result") or "unknown"
        exit_status = info.get("exec_main_status")
        findings.append({
            "severity": "warning",
            "code": "SERVICE_FAILED",
            "message": (
                f"服务 {unit} 当前处于失败状态（ActiveState=failed, SubState={sub_state}, "
                f"Result={result}, ExecMainStatus={exit_status}）。"
                f"建议联动 linux-log-analysis 技能查询该服务的 journal 日志定位具体报错。"
            ),
            "suggested_skill": "linux-log-analysis",
        })
    elif active_state in ("activating", "deactivating", "reloading"):
        findings.append({
            "severity": "info",
            "code": "SERVICE_TRANSITIONING",
            "message": f"服务 {unit} 正处于状态迁移中（{active_state}/{sub_state}），建议稍后重新查询确认终态。",
        })

    if info.get("need_daemon_reload"):
        findings.append({
            "severity": "warning",
            "code": "NEED_DAEMON_RELOAD",
            "message": f"服务 {unit} 磁盘上的单元文件已变更（NeedDaemonReload=yes），当前运行配置可能滞后；需在终端确认后执行 daemon-reload。",
        })

    if info.get("n_restarts", 0) >= 3:
        findings.append({
            "severity": "warning",
            "code": "FREQUENT_RESTARTS",
            "message": f"服务 {unit} 已累计自动重启 {info['n_restarts']} 次，可能存在崩溃循环，建议结合日志排查。",
            "suggested_skill": "linux-log-analysis",
        })

    if any(f["severity"] == "warning" for f in findings):
        diag_status = "attention"
    elif load_state == "unknown" or active_state == "unknown":
        diag_status = "unknown"
    else:
        diag_status = "observed"

    return {"status": diag_status, "findings": findings}


def _parse_list_json(stdout: str) -> list[dict[str, Any]]:
    data = json.loads(stdout)
    if not isinstance(data, list):
        raise ValueError("list-units JSON must be a list")
    items = []
    for row in data:
        if not isinstance(row, dict) or "unit" not in row:
            continue
        items.append({
            "unit": str(row.get("unit", "")),
            "load_state": str(row.get("load", "unknown")),
            "active_state": str(row.get("active", "unknown")),
            "sub_state": str(row.get("sub", "unknown")),
            "description": sanitize_text(str(row.get("description", "")), max_len=160),
        })
    return items


def _parse_list_plain(stdout: str) -> list[dict[str, Any]]:
    items = []
    for line in stdout.splitlines():
        line = line.strip()
        if not line:
            continue
        parts = line.split(None, 4)
        if len(parts) < 4:
            continue
        items.append({
            "unit": parts[0],
            "load_state": parts[1],
            "active_state": parts[2],
            "sub_state": parts[3],
            "description": sanitize_text(parts[4] if len(parts) > 4 else "", max_len=160),
        })
    return items


def list_services(
    scope: str = "user",
    *,
    state: str = "all",
    pattern: Optional[str] = None,
    limit: int = 50,
    timeout: int = 10,
    max_bytes: int = DEFAULT_MAX_OUTPUT_BYTES,
    runner=run_command,
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """只读列出 systemd 服务（优先 --output=json，旧版自动回退 --plain）。"""
    evidences: list[dict[str, Any]] = []
    base = ["systemctl", *scope_flags(scope), "list-units", "--type=service", "--all", "--no-pager"]
    if state != "all":
        base.append(f"--state={state}")
    pattern_args = ["--", pattern] if pattern else []

    # 优先 systemd 250+ (openKylin 2.0/3.0) JSON 输出
    json_argv = [*base, "--output=json", *pattern_args]
    res = runner(json_argv, scope=scope, timeout=timeout, max_bytes=max_bytes)

    items: Optional[list[dict[str, Any]]] = None
    used_format = "json"
    if not res.timed_out and not res.output_limited and res.returncode == 0:
        try:
            items = _parse_list_json(res.stdout)
            evidences.append(_make_evidence("list_units_json", res, "ok"))
        except (ValueError, json.JSONDecodeError):
            evidences.append(_make_evidence("list_units_json", res, "invalid_output_fallback"))
    elif not res.timed_out and not res.output_limited and res.returncode != 0:
        # 若因旧版 systemctl 不认识 --output 选项失败，则回退到 --plain
        if re.search(r"unrecognized option|invalid option|output", res.stderr, re.IGNORECASE):
            evidences.append(_make_evidence("list_units_json", res, "unsupported_option_fallback"))
        else:
            raise classify_systemctl_failure(res, scope, max_bytes=max_bytes)
    else:
        raise classify_systemctl_failure(res, scope, max_bytes=max_bytes)

    if items is None:
        used_format = "plain"
        plain_argv = [*base, "--plain", "--no-legend", *pattern_args]
        res_plain = runner(plain_argv, scope=scope, timeout=timeout, max_bytes=max_bytes)
        if res_plain.timed_out or res_plain.output_limited or res_plain.returncode != 0:
            raise classify_systemctl_failure(res_plain, scope, max_bytes=max_bytes)
        items = _parse_list_plain(res_plain.stdout)
        evidences.append(_make_evidence("list_units_plain", res_plain, "ok"))

    total_matched = len(items)
    truncated = total_matched > limit
    returned = items[:limit]
    failed_units = [item["unit"] for item in items if item["active_state"] == "failed"]

    data = {
        "scope": scope,
        "state_filter": state,
        "pattern": pattern,
        "format_used": used_format,
        "total_matched": total_matched,
        "returned_count": len(returned),
        "truncated": truncated,
        "failed_count": len(failed_units),
        "failed_units": failed_units[:20],
        "failed_units_truncated": len(failed_units) > 20,
        "services": returned,
    }
    return data, evidences


def execute_systemctl_mutation(
    action: str,
    unit: str,
    scope: str = "user",
    *,
    timeout: int = 15,
    max_bytes: int = DEFAULT_MAX_OUTPUT_BYTES,
    runner=run_command,
) -> dict[str, Any]:
    """执行已通过 Plan-Confirm 复核的白名单变更动作（绝不提权、绝不弹窗）。"""
    argv = [
        "systemctl",
        *scope_flags(scope),
        action,
        "--no-pager",
        "--no-ask-password",
        "--",
        unit,
    ]
    res = runner(argv, scope=scope, timeout=timeout, max_bytes=max_bytes)
    if res.timed_out or res.output_limited or res.returncode != 0:
        raise classify_systemctl_failure(res, scope, max_bytes=max_bytes)
    return _make_evidence(f"systemctl_{action}", res, "ok")


def verify_post_condition(
    action: str,
    pre_snapshot: dict[str, Any],
    post_info: dict[str, Any],
) -> tuple[bool, str, dict[str, Any]]:
    """根据回读快照核验变更是否真正达到预期终态（诚实判定，不凭 exit 0 报喜）。"""
    active = post_info.get("active_state", "unknown")
    sub = post_info.get("sub_state", "unknown")
    pre_inv = pre_snapshot.get("invocation_id", "")
    post_inv = post_info.get("invocation_id", "")
    pre_pid = pre_snapshot.get("main_pid", 0)
    post_pid = post_info.get("main_pid", 0)

    post_result = post_info.get("result", "")

    check_details = {
        "expected_action": action,
        "service_type": post_info.get("service_type", "unknown"),
        "pre_active_state": pre_snapshot.get("active_state"),
        "post_active_state": active,
        "post_sub_state": sub,
        "post_result": post_result,
        "pre_invocation_id": pre_inv,
        "post_invocation_id": post_inv,
        "pre_main_pid": pre_pid,
        "post_main_pid": post_pid,
    }

    is_oneshot_completed = (
        post_info.get("service_type") == "oneshot"
        and not post_info.get("remain_after_exit", False)
        and active == "inactive"
        and post_result == "success"
    )

    if action == "start":
        if active == "active":
            return True, f"回读核验通过：服务已处于 active/{sub} 状态。", check_details
        if is_oneshot_completed:
            return True, "回读核验通过：oneshot 服务已成功执行完毕（inactive/dead, Result=success）。", check_details
        return False, f"回读核验未达预期：执行 start 后服务当前为 {active}/{sub}（非 active）。", check_details

    if action == "stop":
        if active == "inactive":
            return True, f"回读核验通过：服务已停止（inactive/{sub}）。", check_details
        return False, f"回读核验未达预期：执行 stop 后服务当前为 {active}/{sub}（非 inactive）。", check_details

    if action == "restart":
        if is_oneshot_completed:
            if pre_inv and post_inv and pre_inv == post_inv:
                return (
                    False,
                    "回读核验告警：oneshot 服务状态为 inactive/dead，但 InvocationID 未变化，无法确认是否完成了新一次执行。",
                    check_details,
                )
            return True, "回读核验通过：oneshot 服务已重新执行完毕（inactive/dead, Result=success）。", check_details
        if active != "active":
            return False, f"回读核验未达预期：执行 restart 后服务当前为 {active}/{sub}（非 active）。", check_details
        if pre_snapshot.get("active_state") == "active" and pre_inv and post_inv and pre_inv == post_inv:
            return (
                False,
                "回读核验告警：服务仍为 active，但 InvocationID 未变化，无法确认是否完成了新实例重启。",
                check_details,
            )
        return True, f"回读核验通过：服务已重启并处于 active/{sub} 状态。", check_details

    if action == "reload":
        check_details["app_config_reload_verified"] = False
        if active == "active" and (not post_result or post_result == "success"):
            return (
                True,
                f"回读核验通过：服务配置重载后保持 active/{sub}（Result={post_result or 'success'}）；"
                "注：systemd 通用回读仅确认服务维持运行与命令结果正常，应用是否已采用新配置请结合应用日志或业务探针核验。",
                check_details,
            )
        if active == "active" and post_result != "success":
            return (
                False,
                f"回读核验告警：服务仍为 active/{sub}，但 Result={post_result}（非 success），重载可能未完全生效。",
                check_details,
            )
        return False, f"回读核验未达预期：执行 reload 后服务当前为 {active}/{sub}（非 active）。", check_details

    return False, f"未知动作 {action} 的回读规则。", check_details


def probe_host_environment(
    scope: str = "user",
    *,
    timeout: int = 10,
    max_bytes: int = DEFAULT_MAX_OUTPUT_BYTES,
    runner=run_command,
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """只读探测 openKylin/Linux 主机的 systemd 版本、总线连通性与当前权限边界。"""
    evidences: list[dict[str, Any]] = []
    systemctl_path = shutil.which("systemctl", path=SAFE_PATH)
    version_str = None
    systemd_major = None

    if systemctl_path:
        res_ver = runner(["systemctl", "--version"], scope=scope, timeout=timeout, max_bytes=max_bytes)
        if not res_ver.timed_out and not res_ver.output_limited and res_ver.returncode == 0:
            first_line = res_ver.stdout.splitlines()[0].strip() if res_ver.stdout.splitlines() else ""
            version_str = sanitize_text(first_line, max_len=120)
            m = re.search(r"systemd\s+(\d+)", first_line)
            if m:
                systemd_major = int(m.group(1))
            evidences.append(_make_evidence("systemctl_version", res_ver, "ok"))
        else:
            evidences.append(_make_evidence("systemctl_version", res_ver, "failed"))

    scope_state = "unknown"
    scope_error = None
    if systemctl_path:
        res_state = runner(
            ["systemctl", *scope_flags(scope), "is-system-running", "--no-pager"],
            scope=scope,
            timeout=timeout,
            max_bytes=max_bytes,
        )
        # is-system-running 在 degraded/starting 时退出码为 1，但 stdout 仍包含有效状态词
        out_word = res_state.stdout.strip().splitlines()[0] if res_state.stdout.strip() else ""
        if out_word in ("running", "degraded", "starting", "initializing", "maintenance", "stopping"):
            scope_state = out_word
            evidences.append(_make_evidence(f"{scope}_manager_state", res_state, "ok"))
        else:
            scope_error = sanitize_text(res_state.stderr.strip() or res_state.stdout.strip(), max_len=200)
            evidences.append(_make_evidence(f"{scope}_manager_state", res_state, "unavailable"))

    os_release = {}
    os_release_path = Path("/etc/os-release")
    if os_release_path.is_file():
        try:
            for line in os_release_path.read_text(encoding="utf-8", errors="replace").splitlines():
                if "=" in line and not line.startswith("#"):
                    k, v = line.split("=", 1)
                    if k in ("ID", "NAME", "VERSION", "VERSION_ID", "PRETTY_NAME"):
                        os_release[k.lower()] = v.strip().strip('"')
        except OSError:
            pass

    uid = os.getuid() if hasattr(os, "getuid") else None
    is_root = (uid == 0) if uid is not None else False
    data = {
        "platform": sys.platform,
        "os_release": os_release,
        "systemctl_available": systemctl_path is not None,
        "systemd_version": version_str,
        "systemd_major": systemd_major,
        "json_list_supported": bool(systemd_major is not None and systemd_major >= 250),
        "scope": scope,
        "scope_manager_state": scope_state,
        "scope_error": scope_error,
        "current_uid": uid,
        "is_root": is_root,
    }
    return data, evidences
