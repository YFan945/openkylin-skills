#!/usr/bin/env python3
# SPDX-License-Identifier: MulanPSL-2.0
"""linux-systemd —— openKylin/Linux systemd 服务只读巡检与 Plan-Confirm 受控管理 CLI。

只读子命令（无需确认，不修改系统状态）：
  status        通过 systemctl show 查询单个 .service 单元机器可读属性并给出诊断发现
  list          列出服务列表（优先 systemd 250+ JSON，旧版自动回退 plain）
  verify-host   探测本机 systemd 版本、总线连通性与宿主确认门禁状态
  inspect-plan  查看已保存计划的状态、TTL 与手工执行命令

受控变更四步安全闭环（仅限白名单 start/stop/restart/reload，默认 user 作用域）：
  plan          采集操作前快照、执行安全基线策略检查、生成带 TTL 与摘要的单次计划
  execute       校验宿主签名回执（或交互式终端短语）、核验 TOCTOU 状态漂移、执行并回读终态

仅依赖 Python 3.9+ 标准库；stdout 始终输出单个 UTF-8 JSON 文档。
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
import sys
from typing import Any, Callable, Optional

SCRIPTS_DIR = Path(__file__).resolve().parent
SKILL_DIR = SCRIPTS_DIR.parent
CONFIG_PATH = SKILL_DIR / "config.json"

if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from plan_confirm import (  # noqa: E402
    AuditLogger,
    DEFAULT_PROTECTED_UNITS,
    PLAN_ID_RE,
    PlanConfirmError,
    PlanStore,
    PolicyEngine,
    detect_host_confirmation_status,
    detect_state_drift,
    format_utc,
    parse_utc,
    resolve_audit_file,
    resolve_state_dir,
    sanitize_text,
    utc_now,
    verify_host_receipt,
    verify_interactive_tty_confirmation,
)
from systemd_ops import (  # noqa: E402
    DRIFT_SNAPSHOT_FIELDS,
    SystemdOpError,
    diagnose_unit_status,
    execute_systemctl_mutation,
    extract_drift_snapshot,
    list_services,
    probe_host_environment,
    query_unit_status,
    run_command,
    verify_post_condition,
)

SKILL_NAME = "linux-systemd"
SCHEMA_VERSION = "0.2"

DISALLOWED_UNIT_SUFFIXES = (
    ".socket",
    ".target",
    ".device",
    ".mount",
    ".automount",
    ".swap",
    ".path",
    ".timer",
    ".slice",
    ".scope",
)

UNIT_PREFIX_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9@_.:-]{0,246}$")
GLOB_PATTERN_RE = re.compile(r"^[A-Za-z0-9*?][A-Za-z0-9@_.:*?-]{0,127}$")
VALID_LIST_STATES = ("all", "running", "failed", "inactive", "activating", "deactivating", "reloading", "dead", "exited")

DEFAULT_POLICY: dict[str, Any] = {
    "default_scope": "user",
    "allowed_scopes": ["user", "system"],
    "allowed_mutations": ["start", "stop", "restart", "reload"],
    "allow_unlisted_user_units": True,
    "user_unit_allowlist": [],
    "allow_unlisted_system_units": False,
    "system_unit_allowlist": [],
    "protected_units": list(DEFAULT_PROTECTED_UNITS),
    "plan_ttl_default_sec": 180,
    "plan_ttl_min_sec": 30,
    "plan_ttl_max_sec": 600,
    "read_timeout_default_sec": 10,
    "mutation_timeout_default_sec": 15,
    "timeout_max_sec": 30,
    "max_output_bytes": 262144,
    "list_limit_default": 50,
    "list_limit_max": 200,
    "state_dir": "~/.local/state/openkylin-skills/linux-systemd",
    "audit_file": "~/.local/state/openkylin-skills/linux-systemd/audit.jsonl",
    "max_stored_nonces": 500,
}


class SkillError(Exception):
    def __init__(
        self,
        code: str,
        message: str,
        exit_code: int = 2,
        details: Optional[dict[str, Any]] = None,
        evidence: Optional[list[dict[str, Any]]] = None,
    ):
        super().__init__(message)
        self.code = code
        self.exit_code = exit_code
        self.details = details or {}
        self.evidence = evidence or []


class StrictArgumentParser(argparse.ArgumentParser):
    def error(self, message: str) -> None:
        raise SkillError("E_INVALID_ARGUMENT", message, exit_code=2)


def load_policy(config_path: Optional[Path] = None) -> dict[str, Any]:
    """加载安全基线策略配置；配置文件存在但损坏或格式非法时强制 fail-closed。"""
    policy = dict(DEFAULT_POLICY)
    path = config_path or CONFIG_PATH
    if not path.exists():
        return policy
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise SkillError(
            "E_CONFIG_INVALID",
            f"策略配置文件 {path.name} 不可读或 JSON 语法损坏，为防止静默降级安全基线已拒绝执行（fail-closed）",
            exit_code=5,
        ) from exc
    if not isinstance(raw, dict):
        raise SkillError(
            "E_CONFIG_INVALID",
            f"策略配置文件 {path.name} 顶层必须是 JSON 对象（fail-closed）",
            exit_code=5,
        )
    raw_policy = raw.get("policy")
    if raw_policy is not None and not isinstance(raw_policy, dict):
        raise SkillError(
            "E_CONFIG_INVALID",
            f"策略配置文件 {path.name} 的 policy 字段必须是 JSON 对象（fail-closed）",
            exit_code=5,
        )
    if isinstance(raw_policy, dict):
        policy.update(raw_policy)
    return policy


def normalize_unit_name(value: str, *, allow_template: bool = False) -> str:
    """严格校验并规范化 .service 单元名，拦截选项注入、路径穿越与命令注入。"""
    if not isinstance(value, str) or not value or not value.isascii():
        raise SkillError("E_INVALID_ARGUMENT", "unit 必须为非空 ASCII 服务名", exit_code=2)
    if value.startswith("-") or value.startswith(".") or ".." in value:
        raise SkillError("E_INVALID_ARGUMENT", "unit 不能以选项符号或点号开头，也不能包含 '..'", exit_code=2)
    if any(ch in value for ch in ("/", "\\", "*", "?", "[", "]", " ", "\t", "\n", "\r", ";", "|", "&", "$", "`", "'", '"')):
        raise SkillError("E_INVALID_ARGUMENT", "unit 包含非法字符、通配符或 shell 元字符", exit_code=2)

    lower = value.lower()
    for suffix in DISALLOWED_UNIT_SUFFIXES:
        if lower.endswith(suffix):
            raise SkillError(
                "E_INVALID_ARGUMENT",
                f"当前技能仅管理 .service 服务单元，不支持 {suffix} 类型",
                exit_code=2,
            )

    if value.endswith(".service"):
        prefix = value[:-8]
        normalized = value
    else:
        prefix = value
        normalized = f"{value}.service"

    if not prefix or not UNIT_PREFIX_RE.fullmatch(prefix):
        raise SkillError(
            "E_INVALID_ARGUMENT",
            "unit 格式无效，仅接受字母/数字开头，后接字母、数字或 @_.:- 的服务名",
            exit_code=2,
        )
    if not allow_template and prefix.endswith("@"):
        raise SkillError(
            "E_INVALID_ARGUMENT",
            "模板服务名（以 @.service 结尾）必须指定具体实例名后才能操作",
            exit_code=2,
        )
    return normalized


def validate_pattern(pattern: Optional[str]) -> Optional[str]:
    if pattern is None:
        return None
    if not isinstance(pattern, str) or not pattern or not pattern.isascii():
        raise SkillError("E_INVALID_ARGUMENT", "pattern 必须为非空 ASCII 字符串", exit_code=2)
    if pattern.startswith("-") or ".." in pattern or "/" in pattern or "\\" in pattern:
        raise SkillError("E_INVALID_ARGUMENT", "pattern 不能以 '-' 开头或包含路径字符", exit_code=2)
    if not GLOB_PATTERN_RE.fullmatch(pattern):
        raise SkillError("E_INVALID_ARGUMENT", "pattern 包含非法字符", exit_code=2)
    return pattern


def validate_timeout(timeout: int, policy: dict[str, Any]) -> int:
    max_t = int(policy.get("timeout_max_sec", 30))
    if type(timeout) is not int or not (1 <= timeout <= max_t):
        raise SkillError("E_INVALID_ARGUMENT", f"timeout 必须是 1 到 {max_t} 之间的整数秒", exit_code=2)
    return timeout


def validate_ttl(ttl: int, policy: dict[str, Any]) -> int:
    min_ttl = int(policy.get("plan_ttl_min_sec", 30))
    max_ttl = int(policy.get("plan_ttl_max_sec", 600))
    if type(ttl) is not int or not (min_ttl <= ttl <= max_ttl):
        raise SkillError("E_INVALID_ARGUMENT", f"ttl 必须是 {min_ttl} 到 {max_ttl} 之间的整数秒", exit_code=2)
    return ttl


def ensure_linux(action: str) -> None:
    if not sys.platform.startswith("linux"):
        raise SkillError(
            "E_UNSUPPORTED_PLATFORM",
            f"{action} 需要在 openKylin/Linux 环境下运行（当前平台: {sys.platform}）",
            exit_code=3,
        )


def build_manual_command(action: str, scope: str, unit: str) -> list[str]:
    if scope == "user":
        return ["systemctl", "--user", action, "--", unit]
    return ["sudo", "systemctl", action, "--", unit]


def build_impact_summary(action: str, scope: str, unit: str, pre_info: dict[str, Any]) -> str:
    cur = f"{pre_info.get('active_state', 'unknown')}/{pre_info.get('sub_state', 'unknown')}"
    pid = pre_info.get("main_pid", 0)
    desc_map = {
        "start": f"将在 {scope} 作用域启动服务 {unit}（当前状态: {cur}）",
        "stop": f"将在 {scope} 作用域停止服务 {unit}（当前状态: {cur}, MainPID={pid}），依赖该服务的任务可能中断",
        "restart": f"将在 {scope} 作用域重启服务 {unit}（当前状态: {cur}, MainPID={pid}），进程连接将短暂中断",
        "reload": f"将在 {scope} 作用域重载服务 {unit} 的配置（当前状态: {cur}, MainPID={pid}）",
    }
    return desc_map.get(action, f"将在 {scope} 作用域对 {unit} 执行 {action}")


def envelope(
    *,
    phase: str = "read",
    action: Optional[str] = None,
    status: str = "ok",
    request: Optional[dict[str, Any]] = None,
    data: Optional[dict[str, Any]] = None,
    diagnosis: Optional[dict[str, Any]] = None,
    evidence: Optional[list[dict[str, Any]]] = None,
    errors: Optional[list[dict[str, Any]]] = None,
) -> dict[str, Any]:
    return {
        "schema_version": SCHEMA_VERSION,
        "skill": SKILL_NAME,
        "phase": phase,
        "execution_supported": sys.platform.startswith("linux"),
        "action": action,
        "status": status,
        "request": request,
        "data": data if data is not None else {},
        "diagnosis": diagnosis if diagnosis is not None else {"status": "not_run", "findings": []},
        "evidence": evidence if evidence is not None else [],
        "errors": errors if errors is not None else [],
    }


def _check_bypass_flags(args: argparse.Namespace) -> None:
    if any(
        getattr(args, attr, False)
        for attr in ("bypass_yes", "bypass_force", "sub_bypass_yes", "sub_bypass_force")
    ):
        raise SkillError(
            "E_MODEL_BYPASS_REJECTED",
            "安全策略禁止通过 --yes/-y/--force/--auto-approve 等布尔参数跳过确认门禁；"
            "必须通过可信宿主签名回执（--receipt/--receipt-json）或真实交互式终端确认短语执行，"
            "或在无宿主门禁时按计划中的 manual_command 由用户在终端手动执行",
            exit_code=2,
        )


def handle_status(args: argparse.Namespace, policy: dict[str, Any], runner=run_command) -> tuple[int, dict[str, Any]]:
    unit = normalize_unit_name(args.unit, allow_template=True)
    scope = args.scope
    timeout = validate_timeout(args.timeout, policy)
    req = {"action": "status", "unit": unit, "scope": scope, "timeout": timeout}
    ensure_linux("status")

    max_bytes = int(policy.get("max_output_bytes", 262144))
    info, ev = query_unit_status(unit, scope=scope, timeout=timeout, max_bytes=max_bytes, runner=runner)
    diag = diagnose_unit_status(info, scope)
    policy_engine = PolicyEngine(policy)
    protected_rule = policy_engine.is_protected(unit)

    data = {
        "scope": scope,
        "service": info,
        "protected_by_baseline": protected_rule is not None,
        "protected_rule": protected_rule,
    }
    return 0, envelope(
        phase="read",
        action="status",
        status="ok",
        request=req,
        data=data,
        diagnosis=diag,
        evidence=[ev],
    )


def handle_list(args: argparse.Namespace, policy: dict[str, Any], runner=run_command) -> tuple[int, dict[str, Any]]:
    scope = args.scope
    state = args.state
    pattern = validate_pattern(args.pattern)
    max_limit = int(policy.get("list_limit_max", 200))
    if type(args.limit) is not int or not (1 <= args.limit <= max_limit):
        raise SkillError("E_INVALID_ARGUMENT", f"limit 必须是 1 到 {max_limit} 之间的整数", exit_code=2)
    timeout = validate_timeout(args.timeout, policy)
    req = {
        "action": "list",
        "scope": scope,
        "state": state,
        "pattern": pattern,
        "limit": args.limit,
        "timeout": timeout,
    }
    ensure_linux("list")

    max_bytes = int(policy.get("max_output_bytes", 262144))
    data, evidences = list_services(
        scope=scope,
        state=state,
        pattern=pattern,
        limit=args.limit,
        timeout=timeout,
        max_bytes=max_bytes,
        runner=runner,
    )
    findings: list[dict[str, Any]] = []
    if data["failed_count"] > 0:
        findings.append({
            "severity": "warning",
            "code": "FAILED_SERVICES_DETECTED",
            "message": (
                f"在 {scope} 作用域发现 {data['failed_count']} 个失败服务："
                f"{', '.join(data['failed_units'][:10])}。建议先对单个服务运行 status，再联动 linux-log-analysis 排查日志。"
            ),
            "suggested_skill": "linux-log-analysis",
        })
    if data["truncated"]:
        findings.append({
            "severity": "info",
            "code": "LIST_TRUNCATED",
            "message": f"共匹配 {data['total_matched']} 个服务，按 limit={args.limit} 返回前 {data['returned_count']} 项，可用 --pattern 或 --state 缩小范围。",
        })
    diag_status = "attention" if data["failed_count"] > 0 else "observed"
    return 0, envelope(
        phase="read",
        action="list",
        status="ok",
        request=req,
        data=data,
        diagnosis={"status": diag_status, "findings": findings},
        evidence=evidences,
    )


def handle_verify_host(
    args: argparse.Namespace,
    policy: dict[str, Any],
    runner=run_command,
) -> tuple[int, dict[str, Any]]:
    scope = args.scope
    timeout = validate_timeout(args.timeout, policy)
    req = {"action": "verify-host", "scope": scope, "timeout": timeout}
    host_gate = detect_host_confirmation_status()

    if not sys.platform.startswith("linux"):
        data = {
            "platform": sys.platform,
            "systemctl_available": False,
            "host_confirmation_gate": host_gate,
            "recommended_mode": "unsupported_platform",
        }
        return 0, envelope(
            phase="read",
            action="verify-host",
            status="partial",
            request=req,
            data=data,
            diagnosis={
                "status": "attention",
                "findings": [{
                    "severity": "warning",
                    "code": "NON_LINUX_PLATFORM",
                    "message": f"当前运行平台为 {sys.platform}，仅支持在 openKylin/Linux 上执行 systemd 查询与受控变更。",
                }],
            },
        )

    max_bytes = int(policy.get("max_output_bytes", 262144))
    env_data, evidences = probe_host_environment(
        scope=scope,
        timeout=timeout,
        max_bytes=max_bytes,
        runner=runner,
    )
    env_data["host_confirmation_gate"] = host_gate
    env_data["recommended_mode"] = (
        "host_confirmed_execute" if host_gate["configured"] else "read_only_plus_plan_export"
    )

    findings: list[dict[str, Any]] = []
    if not env_data["systemctl_available"]:
        findings.append({
            "severity": "warning",
            "code": "SYSTEMCTL_MISSING",
            "message": "系统未安装或 PATH 中未找到 systemctl，无法执行服务管理。",
        })
    elif env_data["scope_manager_state"] == "unknown":
        findings.append({
            "severity": "warning",
            "code": "SCOPE_BUS_UNAVAILABLE",
            "message": f"{scope} 作用域 systemd 管理器当前不可达：{env_data.get('scope_error') or '未知原因'}",
        })
    if not host_gate["configured"]:
        findings.append({
            "severity": "info",
            "code": "HOST_GATE_EXPORT_ONLY",
            "message": host_gate["reason"],
        })

    diag_status = "attention" if any(f["severity"] == "warning" for f in findings) else "observed"
    return 0, envelope(
        phase="read",
        action="verify-host",
        status="ok",
        request=req,
        data=env_data,
        diagnosis={"status": diag_status, "findings": findings},
        evidence=evidences,
    )


def _evaluate_resolved_unit_policy(
    engine: PolicyEngine,
    mutation: str,
    scope: str,
    unit_info: dict[str, Any],
    fallback_unit: str,
) -> tuple[str, Any]:
    """对 systemd 解析后的规范名（Id）及全部别名（Names）执行二次策略基线校验，防止 Alias 绕过黑名单。"""
    canonical_unit = unit_info.get("unit") or fallback_unit
    all_names: list[str] = []
    for name in [canonical_unit, *(unit_info.get("names") or [])]:
        if isinstance(name, str) and name and name not in all_names:
            all_names.append(name)

    for candidate in all_names:
        protected_rule = engine.is_protected(candidate)
        if protected_rule is not None:
            raise SkillError(
                "E_PROTECTED_UNIT",
                f"服务 {fallback_unit} 解析后的规范名/别名 {candidate} 命中受保护关键服务基线规则 ({protected_rule})，"
                "禁止通过别名绕过安全基线执行写变更",
                exit_code=5,
                details={
                    "requested_unit": fallback_unit,
                    "canonical_unit": canonical_unit,
                    "matched_alias": candidate,
                    "matched_rule": protected_rule,
                    "risk_level": "critical",
                },
            )

    decision = engine.evaluate_mutation(mutation, scope, canonical_unit)
    if not decision.allowed:
        exit_code = 2 if decision.code == "E_INVALID_ARGUMENT" else 5
        raise SkillError(
            decision.code or "E_POLICY_DENIED",
            decision.reason or "安全基线策略拒绝本次变更请求",
            exit_code=exit_code,
            details={
                "requested_unit": fallback_unit,
                "canonical_unit": canonical_unit,
                "matched_rule": decision.matched_rule,
                "risk_level": decision.risk_level,
            },
        )
    return canonical_unit, decision


def handle_plan(
    args: argparse.Namespace,
    policy: dict[str, Any],
    *,
    runner=run_command,
    now_fn: Optional[Callable[[], Any]] = None,
) -> tuple[int, dict[str, Any]]:
    _check_bypass_flags(args)
    mutation = args.mutation
    unit = normalize_unit_name(args.unit, allow_template=False)
    scope = args.scope
    ttl = validate_ttl(args.ttl, policy)
    timeout = validate_timeout(args.timeout, policy)
    req = {
        "action": "plan",
        "mutation": mutation,
        "unit": unit,
        "scope": scope,
        "ttl": ttl,
        "timeout": timeout,
        "reason": sanitize_text(args.reason, max_len=200) if args.reason else None,
    }

    # 第一道防线：入参级策略基线校验（无需接触目标系统即可先拦截明显违规）
    engine = PolicyEngine(policy)
    decision = engine.evaluate_mutation(mutation, scope, unit)
    if not decision.allowed:
        exit_code = 2 if decision.code == "E_INVALID_ARGUMENT" else 5
        raise SkillError(
            decision.code or "E_POLICY_DENIED",
            decision.reason or "安全基线策略拒绝本次变更请求",
            exit_code=exit_code,
            details={"matched_rule": decision.matched_rule, "risk_level": decision.risk_level},
        )

    ensure_linux("plan")
    max_bytes = int(policy.get("max_output_bytes", 262144))
    pre_info, ev = query_unit_status(unit, scope=scope, timeout=timeout, max_bytes=max_bytes, runner=runner)

    if pre_info["load_state"] == "not-found":
        raise SkillError(
            "E_UNIT_NOT_FOUND",
            f"在 {scope} 作用域未找到服务 {unit}（LoadState=not-found），无法生成变更计划",
            exit_code=1,
            evidence=[ev],
        )
    if pre_info["load_state"] == "masked":
        raise SkillError(
            "E_UNIT_MASKED",
            f"服务 {unit} 当前为 masked 状态，禁止通过本技能直接变更",
            exit_code=5,
            evidence=[ev],
        )

    # 第二道防线：对 systemd 解析后的真实规范名（Id）及全部别名（Names）复核安全基线，防止 Alias 绕过
    try:
        canonical_unit, canonical_decision = _evaluate_resolved_unit_policy(engine, mutation, scope, pre_info, unit)
    except SkillError as exc:
        exc.evidence = [ev]
        raise

    if mutation == "reload":
        if not pre_info.get("can_reload", False):
            raise SkillError(
                "E_ACTION_NOT_SUPPORTED",
                f"服务 {canonical_unit} 未定义 ExecReload（CanReload=no），不支持 reload；如需生效请规划 restart",
                exit_code=2,
                evidence=[ev],
            )
        if pre_info.get("active_state") != "active":
            raise SkillError(
                "E_INVALID_STATE",
                f"服务 {canonical_unit} 当前状态为 {pre_info.get('active_state')}/{pre_info.get('sub_state')}（非 active），"
                "无法执行 reload；如需拉起服务请规划 start",
                exit_code=1,
                evidence=[ev],
            )

    pre_snapshot = extract_drift_snapshot(pre_info)
    manual_cmd = build_manual_command(mutation, scope, canonical_unit)
    impact = build_impact_summary(mutation, scope, canonical_unit, pre_info)
    store = PlanStore(resolve_state_dir(policy), max_stored_nonces=int(policy.get("max_stored_nonces", 500)))
    plan = store.create_plan(
        skill=SKILL_NAME,
        action=mutation,
        scope=scope,
        target=canonical_unit,
        pre_snapshot=pre_snapshot,
        risk_level=canonical_decision.risk_level,
        impact_summary=impact,
        manual_command=manual_cmd,
        ttl_seconds=ttl,
        reason=args.reason,
        now_fn=now_fn,
    )

    findings: list[dict[str, Any]] = []
    if pre_info.get("need_daemon_reload"):
        findings.append({
            "severity": "warning",
            "code": "NEED_DAEMON_RELOAD",
            "message": f"服务 {canonical_unit} 单元文件已变化（NeedDaemonReload=yes），变更后可能仍运行旧定义。",
        })
    if mutation == "start" and pre_info.get("active_state") == "active":
        findings.append({
            "severity": "info",
            "code": "ALREADY_IN_TARGET_STATE",
            "message": f"服务 {canonical_unit} 当前已处于 active/{pre_info.get('sub_state', 'unknown')} 状态，执行 start 通常为幂等无变更操作。",
        })
    elif mutation == "stop" and pre_info.get("active_state") == "inactive":
        findings.append({
            "severity": "info",
            "code": "ALREADY_IN_TARGET_STATE",
            "message": f"服务 {canonical_unit} 当前已处于 inactive/{pre_info.get('sub_state', 'unknown')} 状态，执行 stop 通常为幂等无变更操作。",
        })
    if not plan["host_confirmation_available"]:
        findings.append({
            "severity": "info",
            "code": "EXPORT_ONLY_DEGRADATION",
            "message": (
                "当前宿主未配置可信确认门禁，已自动降级为计划导出模式；"
                "请向用户展示计划影响并建议用户在终端手动执行 manual_command。"
            ),
        })

    return 0, envelope(
        phase="plan",
        action="plan",
        status="planned",
        request=req,
        data={
            "plan": plan,
            "current_service_state": pre_info,
            "next_step": (
                "等待可信宿主向用户展示计划并签发单次确认回执，随后携带 --receipt 调用 execute"
                if plan["host_confirmation_available"]
                else "无宿主确认门禁：向用户展示计划摘要，并由用户在终端手动执行 manual_command"
            ),
        },
        diagnosis={"status": "attention" if any(f["severity"] == "warning" for f in findings) else "observed", "findings": findings},
        evidence=[ev],
    )


def handle_inspect_plan(
    args: argparse.Namespace,
    policy: dict[str, Any],
    *,
    now_fn: Optional[Callable[[], Any]] = None,
) -> tuple[int, dict[str, Any]]:
    store = PlanStore(resolve_state_dir(policy), max_stored_nonces=int(policy.get("max_stored_nonces", 500)))
    plan = store.load_plan(args.plan_id)
    now = utc_now(now_fn)
    expired = plan["status"] == "pending" and now > parse_utc(plan["expires_at"])
    return 0, envelope(
        phase="inspect",
        action="inspect-plan",
        status="ok",
        request={"action": "inspect-plan", "plan_id": args.plan_id},
        data={"plan": plan, "is_expired": expired},
        diagnosis={"status": "observed", "findings": []},
    )


def _load_receipt_arg(receipt_path: Optional[str], receipt_json: Optional[str]) -> Optional[dict[str, Any]]:
    if receipt_path and receipt_json:
        raise SkillError("E_INVALID_ARGUMENT", "--receipt 与 --receipt-json 不能同时指定", exit_code=2)
    if receipt_path:
        path = Path(receipt_path).expanduser()
        if not path.is_file():
            raise SkillError("E_CONFIRMATION_INVALID", "指定的确认回执文件不存在", exit_code=4)
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise SkillError("E_CONFIRMATION_INVALID", "确认回执文件不是合法 JSON", exit_code=4) from exc
        if not isinstance(data, dict):
            raise SkillError("E_CONFIRMATION_INVALID", "确认回执顶层必须是 JSON 对象", exit_code=4)
        return data
    if receipt_json:
        try:
            data = json.loads(receipt_json)
        except ValueError as exc:
            raise SkillError("E_CONFIRMATION_INVALID", "--receipt-json 不是合法 JSON", exit_code=4) from exc
        if not isinstance(data, dict):
            raise SkillError("E_CONFIRMATION_INVALID", "--receipt-json 顶层必须是 JSON 对象", exit_code=4)
        return data
    return None


def handle_execute(
    args: argparse.Namespace,
    policy: dict[str, Any],
    *,
    runner=run_command,
    now_fn: Optional[Callable[[], Any]] = None,
    input_fn: Callable[[str], str] = input,
    is_tty: Optional[bool] = None,
) -> tuple[int, dict[str, Any]]:
    _check_bypass_flags(args)
    if not isinstance(args.plan_id, str) or not PLAN_ID_RE.fullmatch(args.plan_id):
        raise SkillError("E_INVALID_ARGUMENT", "plan_id 必须是 32 位小写十六进制字符串", exit_code=2)
    if args.receipt and args.receipt_json:
        raise SkillError("E_INVALID_ARGUMENT", "--receipt 与 --receipt-json 不能同时指定", exit_code=2)
    timeout = validate_timeout(args.timeout, policy)
    req = {
        "action": "execute",
        "plan_id": args.plan_id,
        "interactive": bool(args.interactive),
        "has_receipt": bool(args.receipt or args.receipt_json),
        "timeout": timeout,
    }
    ensure_linux("execute")

    store = PlanStore(resolve_state_dir(policy), max_stored_nonces=int(policy.get("max_stored_nonces", 500)))
    audit = AuditLogger(resolve_audit_file(policy))
    max_bytes = int(policy.get("max_output_bytes", 262144))
    evidences: list[dict[str, Any]] = []
    receipt = _load_receipt_arg(args.receipt, args.receipt_json)
    interactive_confirmation: Optional[dict[str, Any]] = None

    # 若使用交互式终端确认，必须在排他锁之外等待用户输入，避免阻塞全局锁，且输入后在锁内重新复检 TTL
    if receipt is None and args.interactive:
        preview_plan = store.load_plan(args.plan_id)
        if preview_plan.get("status") != "pending":
            raise PlanConfirmError(
                "E_PLAN_ALREADY_USED",
                f"计划 {preview_plan['plan_id']} 状态为 {preview_plan.get('status')}，单次授权不可复用，请重新生成计划",
                exit_code=4,
                details={"plan_status": preview_plan.get("status")},
            )
        if utc_now(now_fn) > parse_utc(preview_plan["expires_at"]):
            with store.exclusive_lock():
                locked_plan = store.load_plan(args.plan_id)
                store.check_pending_and_fresh(locked_plan, now_fn=now_fn)
        interactive_confirmation = verify_interactive_tty_confirmation(
            preview_plan, input_fn=input_fn, is_tty=is_tty, now_fn=now_fn
        )

    # 在排他锁保护下完成计划重加载、TTL 复检、回执校验、漂移复核与单次消费标记，杜绝并发重放与等待期过期
    with store.exclusive_lock():
        # 1. 加载计划 + 完整性校验 + 单次状态与 TTL 校验（含交互等待后的二次 TTL 复检）
        plan = store.load_plan(args.plan_id)
        store.check_pending_and_fresh(plan, now_fn=now_fn)

        mutation = plan["action"]
        scope = plan["scope"]
        unit = normalize_unit_name(plan["target"], allow_template=False)

        # 2. 复核安全基线策略（防止计划生成后安全基线收紧）
        engine = PolicyEngine(policy)
        decision = engine.evaluate_mutation(mutation, scope, unit)
        if not decision.allowed:
            plan["status"] = "aborted_policy"
            plan["consumed_at"] = format_utc(utc_now(now_fn))
            store.update_plan(plan)
            audit.append({
                "skill": SKILL_NAME,
                "plan_id": plan["plan_id"],
                "action": mutation,
                "scope": scope,
                "unit": unit,
                "outcome": "aborted_policy",
                "error_code": decision.code,
            }, now_fn=now_fn)
            raise SkillError(decision.code or "E_POLICY_DENIED", decision.reason or "安全策略拒绝执行", exit_code=5)

        # 3. 校验宿主显式确认（绝不接受模型布尔参数）
        if receipt is not None:
            confirmation = verify_host_receipt(plan, receipt, store, now_fn=now_fn)
        elif interactive_confirmation is not None:
            confirmation = interactive_confirmation
        else:
            raise SkillError(
                "E_HOST_GATE_UNAVAILABLE",
                "未提供可信宿主确认回执（--receipt/--receipt-json），且未进入交互式终端确认；"
                "已阻止写操作，请向用户展示 manual_command 由用户在终端手动执行",
                exit_code=4,
                details={"manual_command": plan.get("manual_command", [])},
            )

        # 4. 执行前 TOCTOU 状态漂移复核 + 规范名/别名二次安全基线复核
        recheck_info, ev_recheck = query_unit_status(
            unit, scope=scope, timeout=timeout, max_bytes=max_bytes, runner=runner
        )
        ev_recheck["check"] = "pre_execute_drift_recheck"
        evidences.append(ev_recheck)

        try:
            _evaluate_resolved_unit_policy(engine, mutation, scope, recheck_info, unit)
        except SkillError as exc:
            plan["status"] = "aborted_policy"
            plan["consumed_at"] = format_utc(utc_now(now_fn))
            plan["confirmation_channel"] = confirmation["channel"]
            store.update_plan(plan)
            audit.append({
                "skill": SKILL_NAME,
                "plan_id": plan["plan_id"],
                "action": mutation,
                "scope": scope,
                "unit": unit,
                "outcome": "aborted_policy",
                "error_code": exc.code,
                "confirmation_channel": confirmation["channel"],
            }, now_fn=now_fn)
            exc.evidence = evidences
            raise

        recheck_snapshot = extract_drift_snapshot(recheck_info)
        diffs = detect_state_drift(plan["pre_snapshot"], recheck_snapshot, DRIFT_SNAPSHOT_FIELDS)
        if diffs:
            plan["status"] = "aborted_drift"
            plan["consumed_at"] = format_utc(utc_now(now_fn))
            plan["confirmation_channel"] = confirmation["channel"]
            store.update_plan(plan)
            audit.append({
                "skill": SKILL_NAME,
                "plan_id": plan["plan_id"],
                "action": mutation,
                "scope": scope,
                "unit": unit,
                "outcome": "aborted_drift",
                "confirmation_channel": confirmation["channel"],
                "drift_fields": [d["field"] for d in diffs],
            }, now_fn=now_fn)
            raise SkillError(
                "E_STATE_DRIFT",
                f"执行前复核检测到服务 {unit} 状态已相对计划快照发生漂移（{', '.join(d['field'] for d in diffs)}），"
                "为防止 TOCTOU 误操作已中止执行，请重新生成计划",
                exit_code=5,
                details={
                    "diffs": diffs,
                    "planned_snapshot": plan["pre_snapshot"],
                    "current_snapshot": recheck_snapshot,
                },
                evidence=evidences,
            )

        # 5. 在执行写命令前先原子标记为 consumed 并落盘开始执行审计记录，杜绝并发重放与崩溃审计空窗
        plan["status"] = "consumed"
        plan["consumed_at"] = format_utc(utc_now(now_fn))
        plan["confirmation_channel"] = confirmation["channel"]
        store.update_plan(plan)
        audit.append({
            "skill": SKILL_NAME,
            "plan_id": plan["plan_id"],
            "action": mutation,
            "scope": scope,
            "unit": unit,
            "outcome": "execution_started",
            "confirmation_channel": confirmation["channel"],
            "approver": confirmation.get("approver"),
            "pre_active_state": plan["pre_snapshot"].get("active_state"),
            "pre_main_pid": plan["pre_snapshot"].get("main_pid"),
        }, now_fn=now_fn)

    # 6. 执行白名单变更命令（--no-ask-password，绝不静默提权）
    try:
        ev_exec = execute_systemctl_mutation(
            mutation, unit, scope=scope, timeout=timeout, max_bytes=max_bytes, runner=runner
        )
        evidences.append(ev_exec)
    except SystemdOpError as exc:
        if exc.evidence:
            evidences.append(exc.evidence)
        with store.exclusive_lock():
            plan["status"] = "failed"
            store.update_plan(plan)
        audit.append({
            "skill": SKILL_NAME,
            "plan_id": plan["plan_id"],
            "action": mutation,
            "scope": scope,
            "unit": unit,
            "outcome": "execution_failed",
            "error_code": exc.code,
            "confirmation_channel": confirmation["channel"],
            "pre_active_state": plan["pre_snapshot"].get("active_state"),
        }, now_fn=now_fn)
        raise SkillError(
            exc.code,
            str(exc),
            exit_code=exc.exit_code,
            details={"manual_command": plan.get("manual_command", [])},
            evidence=evidences,
        ) from exc

    # 7. 执行后强制回读终态并验证预期条件（即使回读异常也必须留存审计记录）
    try:
        post_info, ev_post = query_unit_status(
            unit, scope=scope, timeout=timeout, max_bytes=max_bytes, runner=runner
        )
        ev_post["check"] = "post_execute_readback"
        evidences.append(ev_post)
    except SystemdOpError as exc:
        if exc.evidence:
            evidences.append(exc.evidence)
        audit.append({
            "skill": SKILL_NAME,
            "plan_id": plan["plan_id"],
            "action": mutation,
            "scope": scope,
            "unit": unit,
            "outcome": "readback_failed",
            "error_code": exc.code,
            "confirmation_channel": confirmation["channel"],
            "approver": confirmation.get("approver"),
            "pre_active_state": plan["pre_snapshot"].get("active_state"),
        }, now_fn=now_fn)
        raise SkillError(
            exc.code,
            f"变更命令已提交，但执行后回读终态失败，请手动运行 status 核验当前状态：{exc}",
            exit_code=exc.exit_code,
            evidence=evidences,
        ) from exc

    post_ok, post_message, readback_check = verify_post_condition(mutation, plan["pre_snapshot"], post_info)
    diag = diagnose_unit_status(post_info, scope)
    if not post_ok:
        diag["status"] = "attention"
        diag["findings"].insert(0, {
            "severity": "warning",
            "code": "READBACK_MISMATCH",
            "message": post_message,
            "suggested_skill": "linux-log-analysis",
        })

    outcome = "completed" if post_ok else "partial_readback_mismatch"
    audit_entry = audit.append({
        "skill": SKILL_NAME,
        "plan_id": plan["plan_id"],
        "action": mutation,
        "scope": scope,
        "unit": unit,
        "outcome": outcome,
        "confirmation_channel": confirmation["channel"],
        "approver": confirmation.get("approver"),
        "pre_active_state": plan["pre_snapshot"].get("active_state"),
        "post_active_state": post_info.get("active_state"),
        "post_sub_state": post_info.get("sub_state"),
        "pre_main_pid": plan["pre_snapshot"].get("main_pid"),
        "post_main_pid": post_info.get("main_pid"),
    }, now_fn=now_fn)

    return (0 if post_ok else 1), envelope(
        phase="execute",
        action="execute",
        status="completed" if post_ok else "partial",
        request=req,
        data={
            "plan_id": plan["plan_id"],
            "mutation": mutation,
            "scope": scope,
            "unit": unit,
            "confirmation": confirmation,
            "drift_checked": True,
            "pre_snapshot": plan["pre_snapshot"],
            "post_service_state": post_info,
            "readback_verified": post_ok,
            "readback_summary": post_message,
            "readback_check": readback_check,
            "audit_recorded": True,
            "audit_recorded_at": audit_entry["recorded_at"],
        },
        diagnosis=diag,
        evidence=evidences,
    )


def _add_bypass_trap_flags(parser: argparse.ArgumentParser, *, prefix: str = "") -> None:
    parser.add_argument(
        "-y", "--yes", "--auto-approve", dest=f"{prefix}bypass_yes", action="store_true", help=argparse.SUPPRESS
    )
    parser.add_argument(
        "--force", dest=f"{prefix}bypass_force", action="store_true", help=argparse.SUPPRESS
    )


def create_parser(policy: dict[str, Any]) -> StrictArgumentParser:
    default_scope = str(policy.get("default_scope", "user"))
    read_timeout = int(policy.get("read_timeout_default_sec", 10))
    mut_timeout = int(policy.get("mutation_timeout_default_sec", 15))
    default_ttl = int(policy.get("plan_ttl_default_sec", 180))
    default_limit = int(policy.get("list_limit_default", 50))

    parser = StrictArgumentParser(description="openKylin/Linux systemd 服务只读巡检与 Plan-Confirm 受控管理", allow_abbrev=False)
    _add_bypass_trap_flags(parser)
    sub = parser.add_subparsers(dest="subcommand", required=True)

    p_status = sub.add_parser("status", help="只读查询单个 .service 服务状态", allow_abbrev=False)
    p_status.add_argument("--unit", required=True, help="服务名，例如 my-app.service")
    p_status.add_argument("--scope", choices=("user", "system"), default=default_scope, help="作用域（默认 user）")
    p_status.add_argument("--timeout", type=int, default=read_timeout, help="超时时间（秒）")

    p_list = sub.add_parser("list", help="只读列出服务列表", allow_abbrev=False)
    p_list.add_argument("--scope", choices=("user", "system"), default=default_scope, help="作用域（默认 user）")
    p_list.add_argument("--state", choices=VALID_LIST_STATES, default="all", help="按运行状态筛选")
    p_list.add_argument("--pattern", help="安全通配模式，例如 kylin-*.service")
    p_list.add_argument("--limit", type=int, default=default_limit, help="最多返回条数")
    p_list.add_argument("--timeout", type=int, default=read_timeout, help="超时时间（秒）")

    p_verify = sub.add_parser("verify-host", help="只读探测本机 systemd 与宿主确认门禁状态", allow_abbrev=False)
    p_verify.add_argument("--scope", choices=("user", "system"), default=default_scope, help="要探测的作用域")
    p_verify.add_argument("--timeout", type=int, default=read_timeout, help="超时时间（秒）")

    p_plan = sub.add_parser("plan", help="生成受控变更计划（不修改系统状态）", allow_abbrev=False)
    p_plan.add_argument("mutation", choices=("start", "stop", "restart", "reload"), help="白名单写动作")
    p_plan.add_argument("--unit", required=True, help="目标 .service 单元名")
    p_plan.add_argument("--scope", choices=("user", "system"), default=default_scope, help="作用域（默认 user）")
    p_plan.add_argument("--ttl", type=int, default=default_ttl, help="计划有效期（秒）")
    p_plan.add_argument("--reason", help="变更说明（可选，审计前会自动脱敏）")
    p_plan.add_argument("--timeout", type=int, default=read_timeout, help="快照读取超时（秒）")
    _add_bypass_trap_flags(p_plan, prefix="sub_")

    p_exec = sub.add_parser("execute", help="凭宿主确认回执或终端确认短语执行已生成计划", allow_abbrev=False)
    p_exec.add_argument("--plan-id", required=True, help="由 plan 子命令生成的 32 位十六进制 plan_id")
    p_exec.add_argument("--receipt", help="可信宿主签发的 JSON 确认回执文件路径")
    p_exec.add_argument("--receipt-json", help="可信宿主签发的 JSON 确认回执字符串")
    p_exec.add_argument("--interactive", action="store_true", help="仅限真实交互式终端手动输入确认短语")
    p_exec.add_argument("--timeout", type=int, default=mut_timeout, help="执行与回读单步超时（秒）")
    _add_bypass_trap_flags(p_exec, prefix="sub_")

    p_inspect = sub.add_parser("inspect-plan", help="只读查看已保存计划的状态与手工命令", allow_abbrev=False)
    p_inspect.add_argument("--plan-id", required=True, help="计划 ID")

    return parser


def dispatch(
    argv: Optional[list[str]] = None,
    *,
    policy: Optional[dict[str, Any]] = None,
    runner=run_command,
    now_fn: Optional[Callable[[], Any]] = None,
    input_fn: Callable[[str], str] = input,
    is_tty: Optional[bool] = None,
) -> tuple[int, dict[str, Any]]:
    action: Optional[str] = None
    phase = "read"
    try:
        active_policy = policy if policy is not None else load_policy()
        parser = create_parser(active_policy)
        args = parser.parse_args(argv)
        action = args.subcommand
        phase_map = {
            "status": "read",
            "list": "read",
            "verify-host": "read",
            "plan": "plan",
            "execute": "execute",
            "inspect-plan": "inspect",
        }
        phase = phase_map.get(action, "read")
        _check_bypass_flags(args)
        if action == "status":
            phase = "read"
            return handle_status(args, active_policy, runner=runner)
        if action == "list":
            phase = "read"
            return handle_list(args, active_policy, runner=runner)
        if action == "verify-host":
            phase = "read"
            return handle_verify_host(args, active_policy, runner=runner)
        if action == "plan":
            phase = "plan"
            return handle_plan(args, active_policy, runner=runner, now_fn=now_fn)
        if action == "execute":
            phase = "execute"
            return handle_execute(args, active_policy, runner=runner, now_fn=now_fn, input_fn=input_fn, is_tty=is_tty)
        if action == "inspect-plan":
            phase = "inspect"
            return handle_inspect_plan(args, active_policy, now_fn=now_fn)
        raise SkillError("E_INVALID_ARGUMENT", f"不支持的子命令: {action}", exit_code=2)
    except SkillError as exc:
        err_item: dict[str, Any] = {"code": exc.code, "message": str(exc)}
        if exc.details:
            err_item["details"] = exc.details
        return exc.exit_code, envelope(
            phase=phase,
            action=action,
            status="error",
            evidence=exc.evidence,
            errors=[err_item],
        )
    except PlanConfirmError as exc:
        err_item = {"code": exc.code, "message": str(exc)}
        if exc.details:
            err_item["details"] = exc.details
        return exc.exit_code, envelope(
            phase=phase,
            action=action,
            status="error",
            errors=[err_item],
        )
    except SystemdOpError as exc:
        ev = [exc.evidence] if exc.evidence else []
        return exc.exit_code, envelope(
            phase=phase,
            action=action,
            status="error",
            evidence=ev,
            errors=[{"code": exc.code, "message": str(exc)}],
        )


def main(argv: Optional[list[str]] = None) -> int:
    code, report = dispatch(argv)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return code


if __name__ == "__main__":
    raise SystemExit(main())
