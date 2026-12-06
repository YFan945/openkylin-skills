#!/usr/bin/env python3
# SPDX-License-Identifier: MulanPSL-2.0
"""Plan-Confirm 安全框架（通用标准库模块）。

为 openKylin 系统级写操作 Skill 提供统一的四步安全闭环：
  1. 生成计划 Plan（绑定目标、作用域、操作前快照、TTL 与防篡改摘要）
  2. 宿主显式确认（HMAC-SHA256 宿主签名回执 / 交互式终端短语；禁止模型 --yes 绕过；
     无确认门禁时自动降级为 export_only 计划导出）
  3. 复核与防漂移（单次消费防重放、TTL 校验、摘要校验、TOCTOU 状态漂移核验）
  4. 脱敏审计留痕（IP/MAC/凭据脱敏，owner-only 权限落盘）

仅依赖 Python 3.9+ 标准库，可被 linux-systemd、linux-process 等写操作技能复用。
"""

from __future__ import annotations

from contextlib import contextmanager
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta, timezone
import fnmatch
import hashlib
import hmac
import ipaddress
import json
import os
from pathlib import Path
import re
import secrets
import stat
import sys
from typing import Any, Callable, Iterator, Optional

try:
    import fcntl
except ImportError:  # pragma: no cover - Windows
    fcntl = None  # type: ignore[assignment]


PLAN_SCHEMA_VERSION = "1.0"
RECEIPT_VERSION = "1"
PLAN_ID_RE = re.compile(r"^[a-f0-9]{32}$")
NONCE_RE = re.compile(r"^[A-Za-z0-9_-]{16,128}$")
HEX_SHA256_RE = re.compile(r"^[a-f0-9]{64}$")

ENV_STATE_DIR = "OPENKYLIN_SKILL_STATE_DIR"
ENV_CONFIRM_SECRET_FILE = "OPENKYLIN_CONFIRM_SECRET_FILE"

MIN_SECRET_BYTES = 16
MAX_CLOCK_SKEW_SECONDS = 30

# 默认受保护关键服务（openKylin 桌面/核心系统服务 + 通用 Linux 关键守护进程）
DEFAULT_PROTECTED_UNITS = (
    "systemd-*",
    "dbus*",
    "polkit*",
    "NetworkManager*",
    "networkd-dispatcher*",
    "wpa_supplicant*",
    "ssh.service",
    "sshd.service",
    "ssh@*",
    "sshd@*",
    "openssh-server*",
    "lightdm*",
    "gdm*",
    "sddm*",
    "display-manager.service",
    "ukui-*",
    "kylin-wlcom*",
    "kylin-session*",
    "kylin-display*",
    "kylin-greeter*",
    "peony*",
    "pipewire*",
    "pulseaudio*",
    "gvfs-*",
    "xdg-desktop-portal*",
    "fcitx*",
    "ibus*",
    "getty*",
    "serial-getty*",
    "user@*",
    "user-runtime-dir@*",
    "udevd*",
    "firewalld*",
    "ufw*",
    "apparmor*",
    "auditd*",
    "cron.service",
    "rsyslog*",
    "multipathd*",
    "lvm2-*",
    "cryptsetup*",
)

# 脱敏规则：IPv4（保留 127.0.0.1 和 0.0.0.0）、IPv6（保留 ::1 与 ::，不误伤 HH:MM:SS 时间戳）、MAC 地址、常见密钥字段、ANSI 控制符
_IPV4_RE = re.compile(r"\b(?:(?:25[0-5]|2[0-4]\d|1\d\d|[1-9]?\d)\.){3}(?:25[0-5]|2[0-4]\d|1\d\d|[1-9]?\d)\b")
_IPV6_CANDIDATE_RE = re.compile(r"(?<![0-9A-Fa-f:])(?:[0-9A-Fa-f]{0,4}:){2,7}[0-9A-Fa-f]{0,4}(?![0-9A-Fa-f:])")
_MAC_RE = re.compile(r"\b(?:[0-9a-fA-F]{2}[:-]){5}[0-9a-fA-F]{2}\b")
_SECRET_KV_RE = re.compile(
    r"(?i)\b(password|passwd|secret|token|api[_-]?key|authorization)\s*([:=])\s*([^\s,;\"']+)"
)
_ANSI_RE = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")
_CTRL_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


class PlanConfirmError(Exception):
    """Plan-Confirm 框架统一结构化异常。"""

    def __init__(
        self,
        code: str,
        message: str,
        exit_code: int = 4,
        details: Optional[dict[str, Any]] = None,
    ):
        super().__init__(message)
        self.code = code
        self.exit_code = exit_code
        self.details = details or {}


def utc_now(now_fn: Optional[Callable[[], datetime]] = None) -> datetime:
    dt = now_fn() if now_fn is not None else datetime.now(timezone.utc)
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def format_utc(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_utc(value: str) -> datetime:
    if not isinstance(value, str) or not value:
        raise PlanConfirmError("E_PLAN_TAMPERED", "计划时间戳格式无效", exit_code=4)
    normalized = value[:-1] + "+00:00" if value.endswith("Z") else value
    try:
        dt = datetime.fromisoformat(normalized)
    except ValueError as exc:
        raise PlanConfirmError("E_PLAN_TAMPERED", f"计划时间戳无法解析: {value}", exit_code=4) from exc
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def canonical_json(data: Any) -> str:
    return json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def sha256_canonical(data: Any) -> str:
    return hashlib.sha256(canonical_json(data).encode("utf-8")).hexdigest()


def sanitize_text(text: str, max_len: int = 512) -> str:
    """对日志/输出文本做脱敏与控制字符清理，防止凭据泄露和终端注入。"""
    if not isinstance(text, str):
        return ""
    cleaned = _ANSI_RE.sub("", text)
    cleaned = _CTRL_RE.sub("", cleaned)
    cleaned = _SECRET_KV_RE.sub(r"\1\2[REDACTED]", cleaned)
    cleaned = _MAC_RE.sub("[MAC_REDACTED]", cleaned)

    def _mask_ipv4(match: re.Match[str]) -> str:
        ip = match.group(0)
        if ip in ("127.0.0.1", "0.0.0.0"):
            return ip
        return "[IP_REDACTED]"

    def _mask_ipv6(match: re.Match[str]) -> str:
        token = match.group(0)
        try:
            addr = ipaddress.IPv6Address(token)
        except ValueError:
            return token
        if addr.is_loopback or addr.is_unspecified:
            return token
        return "[IPV6_REDACTED]"

    cleaned = _IPV4_RE.sub(_mask_ipv4, cleaned)
    cleaned = _IPV6_CANDIDATE_RE.sub(_mask_ipv6, cleaned)
    if len(cleaned) > max_len:
        cleaned = cleaned[:max_len] + "...[truncated]"
    return cleaned


def _is_posix() -> bool:
    return os.name == "posix"


def _ensure_private_dir(path: Path, *, chmod_existing: bool = False) -> None:
    """确保目录存在；仅对本次新建的目录设置 0700，绝不擅自修改已有父目录权限。"""
    missing: list[Path] = []
    cur = path
    while not cur.exists():
        missing.append(cur)
        parent = cur.parent
        if parent == cur:
            break
        cur = parent

    if missing:
        path.mkdir(parents=True, exist_ok=True)
        if _is_posix():
            for created in reversed(missing):
                try:
                    os.chmod(created, 0o700)
                except OSError:
                    pass
    elif chmod_existing and _is_posix():
        try:
            os.chmod(path, 0o700)
        except OSError:
            pass


def _atomic_write_json(path: Path, payload: Any, *, chmod_existing_parent: bool = False) -> None:
    _ensure_private_dir(path.parent, chmod_existing=chmod_existing_parent)
    tmp_name = f".{path.name}.{secrets.token_hex(6)}.tmp"
    tmp_path = path.parent / tmp_name
    encoded = (json.dumps(payload, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    flags = os.O_WRONLY | os.O_CREAT | os.O_TRUNC
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    fd = os.open(str(tmp_path), flags, 0o600)
    try:
        os.write(fd, encoded)
        os.fsync(fd)
    finally:
        os.close(fd)
    if _is_posix():
        try:
            os.chmod(tmp_path, 0o600)
        except OSError:
            pass
    os.replace(tmp_path, path)


@dataclass(frozen=True)
class PolicyDecision:
    allowed: bool
    risk_level: str
    code: Optional[str] = None
    reason: Optional[str] = None
    matched_rule: Optional[str] = None


class PolicyEngine:
    """服务变更安全基线策略评估器。"""

    def __init__(self, policy: dict[str, Any]):
        self.policy = dict(policy)

    def is_protected(self, unit: str) -> Optional[str]:
        patterns = self.policy.get("protected_units", DEFAULT_PROTECTED_UNITS)
        for pattern in patterns:
            if fnmatch.fnmatchcase(unit, pattern):
                return pattern
        return None

    def evaluate_mutation(self, action: str, scope: str, unit: str) -> PolicyDecision:
        allowed_actions = set(self.policy.get("allowed_mutations", ("start", "stop", "restart", "reload")))
        if action not in allowed_actions:
            return PolicyDecision(
                allowed=False,
                risk_level="high",
                code="E_INVALID_ARGUMENT",
                reason=f"不允许的写操作: {action}",
            )

        allowed_scopes = set(self.policy.get("allowed_scopes", ("user", "system")))
        if scope not in allowed_scopes:
            return PolicyDecision(
                allowed=False,
                risk_level="high",
                code="E_SCOPE_DENIED",
                reason=f"策略禁止的作用域: {scope}",
            )

        protected_rule = self.is_protected(unit)
        if protected_rule is not None:
            return PolicyDecision(
                allowed=False,
                risk_level="critical",
                code="E_PROTECTED_UNIT",
                reason=f"服务 {unit} 命中受保护关键服务基线规则 ({protected_rule})，禁止通过 Agent 执行写变更",
                matched_rule=protected_rule,
            )

        if scope == "system":
            allowlist = list(self.policy.get("system_unit_allowlist", []))
            allow_unlisted = bool(self.policy.get("allow_unlisted_system_units", False))
            matched = next((pat for pat in allowlist if fnmatch.fnmatchcase(unit, pat)), None)
            if not allow_unlisted and matched is None:
                return PolicyDecision(
                    allowed=False,
                    risk_level="high",
                    code="E_UNIT_NOT_ALLOWED",
                    reason=(
                        f"system 作用域服务 {unit} 未在安全基线白名单 system_unit_allowlist 中，"
                        "默认仅允许只读查询；如需放行请由管理员在 config.json 显式配置白名单"
                    ),
                )
            return PolicyDecision(
                allowed=True,
                risk_level="high",
                matched_rule=matched or "system_unlisted_allowed",
            )

        # scope == "user"
        allowlist = list(self.policy.get("user_unit_allowlist", []))
        allow_unlisted = bool(self.policy.get("allow_unlisted_user_units", True))
        matched = next((pat for pat in allowlist if fnmatch.fnmatchcase(unit, pat)), None)
        if not allow_unlisted and matched is None:
            return PolicyDecision(
                allowed=False,
                risk_level="medium",
                code="E_UNIT_NOT_ALLOWED",
                reason=f"user 作用域服务 {unit} 未在安全基线白名单 user_unit_allowlist 中",
            )
        risk = "low" if action in ("start", "reload") else "medium"
        return PolicyDecision(allowed=True, risk_level=risk, matched_rule=matched or "user_default_policy")


def compute_snapshot_digest(action: str, scope: str, target: str, snapshot: dict[str, Any]) -> str:
    return sha256_canonical({
        "action": action,
        "scope": scope,
        "target": target,
        "snapshot": snapshot,
    })


def compute_plan_digest(plan: dict[str, Any]) -> str:
    core = {
        "plan_schema_version": plan["plan_schema_version"],
        "plan_id": plan["plan_id"],
        "skill": plan["skill"],
        "action": plan["action"],
        "scope": plan["scope"],
        "target": plan["target"],
        "created_at": plan["created_at"],
        "expires_at": plan["expires_at"],
        "snapshot_digest": plan["snapshot_digest"],
        "risk_level": plan["risk_level"],
    }
    return sha256_canonical(core)


def compute_receipt_signature(secret: bytes, receipt_payload: dict[str, Any]) -> str:
    core = {
        "version": str(receipt_payload["version"]),
        "plan_id": receipt_payload["plan_id"],
        "plan_digest": receipt_payload["plan_digest"],
        "nonce": receipt_payload["nonce"],
        "approved_at": receipt_payload["approved_at"],
        "approver": receipt_payload["approver"],
    }
    msg = canonical_json(core).encode("utf-8")
    return hmac.new(secret, msg, hashlib.sha256).hexdigest()


def issue_host_receipt(
    plan_id: str,
    plan_digest: str,
    secret: bytes,
    approver: str = "host-ui",
    nonce: Optional[str] = None,
    approved_at: Optional[datetime] = None,
) -> dict[str, Any]:
    """供可信宿主（如 KylinBot/OpenClaw/WorkBuddy 确认门禁）签发单次确认回执的参考实现。"""
    if len(secret) < MIN_SECRET_BYTES:
        raise ValueError(f"宿主确认密钥长度不得少于 {MIN_SECRET_BYTES} 字节")
    payload = {
        "version": RECEIPT_VERSION,
        "plan_id": plan_id,
        "plan_digest": plan_digest,
        "nonce": nonce or secrets.token_hex(16),
        "approved_at": format_utc(approved_at or utc_now()),
        "approver": approver,
    }
    payload["signature"] = compute_receipt_signature(secret, payload)
    return payload


def load_host_secret(secret_file: Optional[str] = None) -> Optional[bytes]:
    """从可信宿主环境变量指向的密钥文件加载 HMAC 密钥。"""
    path_str = secret_file if secret_file is not None else os.environ.get(ENV_CONFIRM_SECRET_FILE)
    if not path_str:
        return None
    path = Path(path_str).expanduser()
    try:
        st = os.lstat(path)
    except OSError as exc:
        raise PlanConfirmError(
            "E_HOST_GATE_MISCONFIGURED",
            f"宿主确认密钥文件不存在或不可访问: {ENV_CONFIRM_SECRET_FILE}",
            exit_code=4,
        ) from exc
    if stat.S_ISLNK(st.st_mode) or not stat.S_ISREG(st.st_mode):
        raise PlanConfirmError(
            "E_HOST_GATE_MISCONFIGURED",
            f"宿主确认密钥必须是普通文件（禁止符号链接或特殊文件）: {ENV_CONFIRM_SECRET_FILE}",
            exit_code=4,
        )
    if st.st_size > 4096:
        raise PlanConfirmError(
            "E_HOST_GATE_MISCONFIGURED",
            "宿主确认密钥文件体积异常（超过 4096 字节），拒绝加载",
            exit_code=4,
        )
    if os.name == "posix":
        mode = stat.S_IMODE(st.st_mode)
        if mode & 0o077:
            raise PlanConfirmError(
                "E_HOST_GATE_MISCONFIGURED",
                "宿主确认密钥文件权限过宽（必须为 owner-only，例如 0600），拒绝加载",
                exit_code=4,
            )
    raw = path.read_bytes().strip()
    if len(raw) < MIN_SECRET_BYTES:
        raise PlanConfirmError(
            "E_HOST_GATE_MISCONFIGURED",
            f"宿主确认密钥长度不足 {MIN_SECRET_BYTES} 字节，拒绝加载",
            exit_code=4,
        )
    return raw


def detect_host_confirmation_status() -> dict[str, Any]:
    """只读探测当前运行环境是否配置了可信宿主确认门禁。"""
    path_str = os.environ.get(ENV_CONFIRM_SECRET_FILE)
    if not path_str:
        return {
            "configured": False,
            "channel": "none",
            "reason": f"未设置 {ENV_CONFIRM_SECRET_FILE}，非交互 Agent 调用将自动降级为只读+计划导出模式",
        }
    try:
        load_host_secret(path_str)
    except PlanConfirmError as exc:
        return {
            "configured": False,
            "channel": "host_hmac_receipt",
            "reason": str(exc),
            "error_code": exc.code,
        }
    return {
        "configured": True,
        "channel": "host_hmac_receipt",
        "reason": "检测到可信宿主签名确认密钥，支持 Plan → 宿主回执确认 → 复核执行闭环",
    }


def detect_state_drift(
    planned_snapshot: dict[str, Any],
    current_snapshot: dict[str, Any],
    fields: tuple[str, ...],
) -> list[dict[str, Any]]:
    """对比计划期与执行前快照，检测 TOCTOU 状态漂移。"""
    diffs = []
    for field in fields:
        planned_val = planned_snapshot.get(field)
        current_val = current_snapshot.get(field)
        if planned_val != current_val:
            diffs.append({
                "field": field,
                "planned": planned_val,
                "current": current_val,
            })
    return diffs


class PlanStore:
    """持久化计划存储（支持防重放、防篡改、TTL 过期与单次消费）。"""

    def __init__(self, state_dir: Path, max_stored_nonces: int = 500):
        self.state_dir = state_dir
        self.plans_dir = state_dir / "plans"
        self.nonces_file = state_dir / "used_nonces.json"
        self.lock_file = state_dir / ".plan_confirm.lock"
        self.max_stored_nonces = max_stored_nonces

    @contextmanager
    def exclusive_lock(self) -> Iterator[None]:
        """POSIX 进程间排他锁，防止并发 execute 竞态重复消费同一计划。"""
        if fcntl is None:
            yield
            return
        _ensure_private_dir(self.state_dir)
        flags = os.O_RDWR | os.O_CREAT
        if hasattr(os, "O_NOFOLLOW"):
            flags |= os.O_NOFOLLOW
        fd = os.open(str(self.lock_file), flags, 0o600)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX)
            yield
        finally:
            try:
                fcntl.flock(fd, fcntl.LOCK_UN)
            finally:
                os.close(fd)

    def _plan_path(self, plan_id: str) -> Path:
        if not isinstance(plan_id, str) or not PLAN_ID_RE.fullmatch(plan_id):
            raise PlanConfirmError("E_INVALID_ARGUMENT", "plan_id 必须是 32 位小写十六进制字符串", exit_code=2)
        return self.plans_dir / f"{plan_id}.json"

    def prune_stale_plans(
        self,
        *,
        retention_seconds: int = 86400,
        now_fn: Optional[Callable[[], datetime]] = None,
    ) -> int:
        """清理超过保留期的终态或已过期计划文件，防止 plans/ 目录无限增长。"""
        if not self.plans_dir.is_dir():
            return 0
        now = utc_now(now_fn)
        cutoff = now - timedelta(seconds=max(0, retention_seconds))
        removed = 0
        for path in self.plans_dir.glob("*.json"):
            try:
                raw = json.loads(path.read_text(encoding="utf-8"))
                if not isinstance(raw, dict):
                    continue
                status = raw.get("status")
                ref_ts_str = raw.get("consumed_at") or raw.get("expires_at")
                if not isinstance(ref_ts_str, str) or not ref_ts_str:
                    continue
                ref_ts = parse_utc(ref_ts_str)
                if status != "pending" and ref_ts < cutoff:
                    path.unlink()
                    removed += 1
                elif status == "pending" and ref_ts < cutoff:
                    path.unlink()
                    removed += 1
            except (OSError, ValueError, PlanConfirmError):
                continue
        return removed

    def create_plan(
        self,
        *,
        skill: str,
        action: str,
        scope: str,
        target: str,
        pre_snapshot: dict[str, Any],
        risk_level: str,
        impact_summary: str,
        manual_command: list[str],
        ttl_seconds: int,
        reason: Optional[str] = None,
        now_fn: Optional[Callable[[], datetime]] = None,
    ) -> dict[str, Any]:
        self.prune_stale_plans(now_fn=now_fn)
        now = utc_now(now_fn)
        expires = now + timedelta(seconds=ttl_seconds)
        plan_id = secrets.token_hex(16)
        snapshot_digest = compute_snapshot_digest(action, scope, target, pre_snapshot)
        host_gate = detect_host_confirmation_status()
        plan = {
            "plan_schema_version": PLAN_SCHEMA_VERSION,
            "plan_id": plan_id,
            "skill": skill,
            "action": action,
            "scope": scope,
            "target": target,
            "status": "pending",
            "created_at": format_utc(now),
            "expires_at": format_utc(expires),
            "ttl_seconds": ttl_seconds,
            "risk_level": risk_level,
            "impact_summary": impact_summary,
            "reason": sanitize_text(reason or "", max_len=200) if reason else None,
            "pre_snapshot": pre_snapshot,
            "snapshot_digest": snapshot_digest,
            "manual_command": manual_command,
            "manual_command_text": " ".join(manual_command),
            "host_confirmation_available": host_gate["configured"],
            "execution_mode": "host_confirmed_execute" if host_gate["configured"] else "export_only",
            "consumed_at": None,
            "confirmation_channel": None,
        }
        plan["plan_digest"] = compute_plan_digest(plan)
        _atomic_write_json(self._plan_path(plan_id), plan)
        return plan

    def load_plan(self, plan_id: str) -> dict[str, Any]:
        path = self._plan_path(plan_id)
        if not path.is_file():
            raise PlanConfirmError("E_PLAN_NOT_FOUND", f"未找到计划 {plan_id}", exit_code=4)
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise PlanConfirmError("E_PLAN_TAMPERED", f"计划文件损坏或不可读: {plan_id}", exit_code=4) from exc
        if not isinstance(data, dict):
            raise PlanConfirmError("E_PLAN_TAMPERED", "计划数据结构无效", exit_code=4)
        self.verify_plan_integrity(data)
        return data

    def verify_plan_integrity(self, plan: dict[str, Any]) -> None:
        required = (
            "plan_schema_version", "plan_id", "skill", "action", "scope", "target",
            "created_at", "expires_at", "pre_snapshot", "snapshot_digest", "plan_digest",
            "risk_level", "status",
        )
        for key in required:
            if key not in plan:
                raise PlanConfirmError("E_PLAN_TAMPERED", f"计划缺少必要字段: {key}", exit_code=4)
        expected_snap = compute_snapshot_digest(
            plan["action"], plan["scope"], plan["target"], plan["pre_snapshot"]
        )
        if not hmac.compare_digest(str(plan["snapshot_digest"]), expected_snap):
            raise PlanConfirmError("E_PLAN_TAMPERED", "计划快照摘要不匹配，疑似被篡改", exit_code=4)
        expected_digest = compute_plan_digest(plan)
        if not hmac.compare_digest(str(plan["plan_digest"]), expected_digest):
            raise PlanConfirmError("E_PLAN_TAMPERED", "计划主体摘要不匹配，疑似被篡改", exit_code=4)

    def update_plan(self, plan: dict[str, Any]) -> None:
        _atomic_write_json(self._plan_path(plan["plan_id"]), plan)

    def check_pending_and_fresh(
        self,
        plan: dict[str, Any],
        now_fn: Optional[Callable[[], datetime]] = None,
    ) -> None:
        status = plan.get("status")
        if status != "pending":
            raise PlanConfirmError(
                "E_PLAN_ALREADY_USED",
                f"计划 {plan['plan_id']} 状态为 {status}，单次授权不可复用，请重新生成计划",
                exit_code=4,
                details={"plan_status": status},
            )
        now = utc_now(now_fn)
        expires_at = parse_utc(plan["expires_at"])
        if now > expires_at:
            plan["status"] = "expired"
            plan["consumed_at"] = format_utc(now)
            self.update_plan(plan)
            raise PlanConfirmError(
                "E_PLAN_EXPIRED",
                f"计划 {plan['plan_id']} 已于 {plan['expires_at']} 过期，请重新生成计划",
                exit_code=4,
                details={"expires_at": plan["expires_at"]},
            )

    def _load_nonces(self) -> list[str]:
        if not self.nonces_file.exists():
            return []
        try:
            data = json.loads(self.nonces_file.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise PlanConfirmError(
                "E_STATE_CORRUPTED",
                "已消费 nonce 防重放记录损坏或不可读，为防止重放攻击已拒绝执行（fail-closed）",
                exit_code=4,
            ) from exc
        if not isinstance(data, list) or not all(isinstance(x, str) for x in data):
            raise PlanConfirmError(
                "E_STATE_CORRUPTED",
                "已消费 nonce 防重放记录格式异常，为防止重放攻击已拒绝执行（fail-closed）",
                exit_code=4,
            )
        return list(data)

    def record_nonce_once(self, nonce: str) -> None:
        if not isinstance(nonce, str) or not NONCE_RE.fullmatch(nonce):
            raise PlanConfirmError("E_CONFIRMATION_INVALID", "回执 nonce 格式无效", exit_code=4)
        used = self._load_nonces()
        if nonce in used:
            raise PlanConfirmError(
                "E_CONFIRMATION_REPLAY",
                "检测到重复使用的确认回执 nonce，拒绝重放",
                exit_code=4,
            )
        used.append(nonce)
        if len(used) > self.max_stored_nonces:
            used = used[-self.max_stored_nonces:]
        _atomic_write_json(self.nonces_file, used)


def verify_host_receipt(
    plan: dict[str, Any],
    receipt: dict[str, Any],
    store: PlanStore,
    *,
    secret: Optional[bytes] = None,
    now_fn: Optional[Callable[[], datetime]] = None,
) -> dict[str, Any]:
    """校验可信宿主签发的单次 HMAC-SHA256 确认回执。"""
    if not isinstance(receipt, dict):
        raise PlanConfirmError("E_CONFIRMATION_INVALID", "确认回执必须是 JSON 对象", exit_code=4)

    loaded_secret = secret if secret is not None else load_host_secret()
    if loaded_secret is None:
        raise PlanConfirmError(
            "E_HOST_GATE_UNAVAILABLE",
            f"当前宿主未配置可信确认密钥 ({ENV_CONFIRM_SECRET_FILE})，无法验证确认回执；"
            "已降级为只读+计划导出模式，请用户在终端手动执行 manual_command",
            exit_code=4,
            details={"manual_command": plan.get("manual_command", [])},
        )

    for key in ("version", "plan_id", "plan_digest", "nonce", "approved_at", "approver", "signature"):
        if key not in receipt or not isinstance(receipt[key], str) or not receipt[key]:
            raise PlanConfirmError("E_CONFIRMATION_INVALID", f"确认回执缺少或无效字段: {key}", exit_code=4)

    if receipt["version"] != RECEIPT_VERSION:
        raise PlanConfirmError("E_CONFIRMATION_INVALID", f"不支持的确认回执版本: {receipt['version']}", exit_code=4)
    if receipt["plan_id"] != plan["plan_id"]:
        raise PlanConfirmError("E_CONFIRMATION_INVALID", "回执 plan_id 与待执行计划不匹配", exit_code=4)
    if not HEX_SHA256_RE.fullmatch(receipt["plan_digest"]) or not hmac.compare_digest(
        receipt["plan_digest"], plan["plan_digest"]
    ):
        raise PlanConfirmError("E_CONFIRMATION_INVALID", "回执 plan_digest 与计划摘要不匹配", exit_code=4)

    now = utc_now(now_fn)
    approved_at = parse_utc(receipt["approved_at"])
    created_at = parse_utc(plan["created_at"])
    expires_at = parse_utc(plan["expires_at"])
    if approved_at > now + timedelta(seconds=MAX_CLOCK_SKEW_SECONDS):
        raise PlanConfirmError("E_CONFIRMATION_INVALID", "回执签发时间异常（超前当前时间）", exit_code=4)
    if approved_at < created_at - timedelta(seconds=MAX_CLOCK_SKEW_SECONDS):
        raise PlanConfirmError("E_CONFIRMATION_INVALID", "回执签发时间早于计划创建时间", exit_code=4)
    if approved_at > expires_at:
        raise PlanConfirmError("E_PLAN_EXPIRED", "回执签发时计划已过期", exit_code=4)

    expected_sig = compute_receipt_signature(loaded_secret, receipt)
    if not HEX_SHA256_RE.fullmatch(receipt["signature"]) or not hmac.compare_digest(
        receipt["signature"], expected_sig
    ):
        raise PlanConfirmError("E_CONFIRMATION_INVALID", "宿主确认回执签名校验失败", exit_code=4)

    store.record_nonce_once(receipt["nonce"])
    return {
        "channel": "host_hmac_receipt",
        "approver": sanitize_text(receipt["approver"], max_len=64),
        "approved_at": receipt["approved_at"],
        "nonce_prefix": receipt["nonce"][:8],
    }


def verify_interactive_tty_confirmation(
    plan: dict[str, Any],
    *,
    input_fn: Callable[[str], str] = input,
    is_tty: Optional[bool] = None,
    now_fn: Optional[Callable[[], datetime]] = None,
) -> dict[str, Any]:
    """交互式终端确认：要求用户输入精确确认短语 `CONFIRM <action> <target>`。"""
    tty_ok = (sys.stdin.isatty() and sys.stdout.isatty()) if is_tty is None else is_tty
    if not tty_ok:
        raise PlanConfirmError(
            "E_HOST_GATE_UNAVAILABLE",
            "当前为非交互环境且未提供宿主签名确认回执；禁止静默执行写操作，请用户在终端手动执行 manual_command",
            exit_code=4,
            details={"manual_command": plan.get("manual_command", [])},
        )
    expected = f"CONFIRM {plan['action']} {plan['target']}"
    prompt = (
        f"[Plan-Confirm] 计划 {plan['plan_id']} 将在 {plan['scope']} 作用域对 {plan['target']} "
        f"执行 {plan['action']}（风险等级: {plan['risk_level']}）。\n"
        f"请输入 `{expected}` 确认执行，其他输入将取消: "
    )
    try:
        answer = input_fn(prompt).strip()
    except (EOFError, KeyboardInterrupt) as exc:
        raise PlanConfirmError("E_CONFIRMATION_REQUIRED", "用户取消了交互式确认", exit_code=4) from exc
    if answer != expected:
        raise PlanConfirmError(
            "E_CONFIRMATION_REQUIRED",
            f"未输入精确确认短语 `{expected}`，已取消执行",
            exit_code=4,
        )
    return {
        "channel": "interactive_tty",
        "approver": "local-tty-user",
        "approved_at": format_utc(utc_now(now_fn)),
    }


class AuditLogger:
    """脱敏审计日志写入器（JSONL, owner-only 0600）。"""

    def __init__(self, audit_file: Path):
        self.audit_file = audit_file

    def append(self, record: dict[str, Any], now_fn: Optional[Callable[[], datetime]] = None) -> dict[str, Any]:
        sanitized = _sanitize_obj(record)
        sanitized["recorded_at"] = format_utc(utc_now(now_fn))
        _ensure_private_dir(self.audit_file.parent)
        line = (json.dumps(sanitized, ensure_ascii=False) + "\n").encode("utf-8")
        flags = os.O_WRONLY | os.O_CREAT | os.O_APPEND
        if hasattr(os, "O_NOFOLLOW"):
            flags |= os.O_NOFOLLOW
        fd = os.open(str(self.audit_file), flags, 0o600)
        try:
            os.write(fd, line)
            os.fsync(fd)
        finally:
            os.close(fd)
        if os.name == "posix":
            try:
                os.chmod(self.audit_file, 0o600)
            except OSError:
                pass
        return sanitized


def _sanitize_obj(obj: Any) -> Any:
    if isinstance(obj, str):
        return sanitize_text(obj)
    if isinstance(obj, dict):
        return {str(k): _sanitize_obj(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_sanitize_obj(v) for v in obj]
    return obj


def resolve_state_dir(policy: dict[str, Any]) -> Path:
    override = os.environ.get(ENV_STATE_DIR)
    if override:
        return Path(override).expanduser()
    return Path(policy.get("state_dir", "~/.local/state/openkylin-skills/linux-systemd")).expanduser()


def resolve_audit_file(policy: dict[str, Any]) -> Path:
    override = os.environ.get(ENV_STATE_DIR)
    if override:
        return Path(override).expanduser() / "audit.jsonl"
    return Path(policy.get("audit_file", "~/.local/state/openkylin-skills/linux-systemd/audit.jsonl")).expanduser()
