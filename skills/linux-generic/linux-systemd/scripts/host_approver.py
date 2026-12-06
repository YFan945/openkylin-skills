#!/usr/bin/env python3
# SPDX-License-Identifier: MulanPSL-2.0
"""linux-systemd 宿主侧参考确认门禁签发器（Host Confirmation Bridge）。

定位与安全边界：
  - 本脚本供**可信宿主进程或真实人类操作者**在独立通道运行，用于向已生成的 Plan 签发
    单次 HMAC-SHA256 确认回执（Channel A），供 `main.py execute --receipt` 验证。
  - **严禁由 LLM/Agent 自动调用**：脚本显式拦截 `--yes`/`-y`/`--force`/`--auto-approve`，
    且拒绝在既无真实交互式终端（TTY）又无桌面确认弹窗（zenity）的非交互环境下静默签发。
  - 仅依赖 Python 3.9+ 标准库（桌面弹窗模式可选调用系统 `zenity`）。
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import secrets
import shlex
import shutil
import subprocess
import sys
from typing import Any, Callable, Optional, Union

SCRIPTS_DIR = Path(__file__).resolve().parent
SKILL_DIR = SCRIPTS_DIR.parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from main import DEFAULT_POLICY, SkillError, load_policy  # noqa: E402
from plan_confirm import (  # noqa: E402
    ENV_CONFIRM_SECRET_FILE,
    MIN_SECRET_BYTES,
    PLAN_ID_RE,
    PlanConfirmError,
    PlanStore,
    _atomic_write_json,
    _ensure_private_dir,
    _is_posix,
    issue_host_receipt,
    load_host_secret,
    resolve_state_dir,
    sanitize_text,
    utc_now,
)

SKILL_NAME = "linux-systemd"
SAFE_GUI_PATH = "/usr/bin:/bin"


class StrictApproverParser(argparse.ArgumentParser):
    def error(self, message: str) -> None:
        raise SkillError("E_INVALID_ARGUMENT", message, exit_code=2)


def _add_bypass_trap_flags(parser: argparse.ArgumentParser, *, prefix: str = "") -> None:
    parser.add_argument(
        "-y", "--yes", "--auto-approve", dest=f"{prefix}bypass_yes", action="store_true", help=argparse.SUPPRESS
    )
    parser.add_argument(
        "--force", dest=f"{prefix}bypass_force", action="store_true", help=argparse.SUPPRESS
    )


def _check_bypass(args: argparse.Namespace) -> None:
    if any(
        getattr(args, attr, False)
        for attr in ("bypass_yes", "bypass_force", "sub_bypass_yes", "sub_bypass_force")
    ):
        raise SkillError(
            "E_MODEL_BYPASS_REJECTED",
            "宿主确认签发器同样禁止 --yes/-y/--force/--auto-approve；必须由真实人类通过终端短语或桌面确认弹窗批准",
            exit_code=2,
        )


def _write_secret_file(path: Path, secret_bytes: bytes, *, overwrite: bool = False) -> None:
    if path.exists() and not overwrite:
        raise SkillError(
            "E_SECRET_ALREADY_EXISTS",
            f"密钥文件已存在：{path}（如需轮换请先手动移除或指定新路径）",
            exit_code=2,
        )
    _ensure_private_dir(path.parent)
    flags = os.O_WRONLY | os.O_CREAT | (os.O_TRUNC if overwrite else os.O_EXCL)
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    fd = os.open(str(path), flags, 0o600)
    try:
        os.write(fd, secret_bytes + b"\n")
        os.fsync(fd)
    finally:
        os.close(fd)
    if _is_posix():
        os.chmod(path, 0o600)


def _format_plan_summary(plan: dict[str, Any]) -> str:
    snap = plan.get("pre_snapshot") or {}
    return (
        f"计划 ID: {plan['plan_id']}\n"
        f"动作: {plan['action']} ({plan['scope']} 作用域)\n"
        f"目标服务: {plan['target']}\n"
        f"风险等级: {plan['risk_level']}\n"
        f"当前状态: {snap.get('active_state', 'unknown')}/{snap.get('sub_state', 'unknown')} "
        f"(MainPID={snap.get('main_pid', 0)})\n"
        f"影响说明: {plan.get('impact_summary', '')}\n"
        f"过期时间: {plan['expires_at']}"
    )


def _confirm_via_zenity(
    plan: dict[str, Any],
    *,
    zenity_runner: Optional[Callable[[list[str]], Union[int, tuple[int, str]]]] = None,
) -> tuple[bool, str]:
    zenity_bin = shutil.which("zenity", path=SAFE_GUI_PATH)
    if zenity_runner is None and not zenity_bin:
        raise PlanConfirmError("E_HOST_GATE_UNAVAILABLE", "系统未安装 zenity，无法打开图形确认弹窗", exit_code=4)
    if zenity_runner is None and not (os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")):
        raise PlanConfirmError(
            "E_HOST_GATE_UNAVAILABLE",
            "当前会话未检测到 DISPLAY / WAYLAND_DISPLAY，无法打开图形确认弹窗",
            exit_code=4,
        )

    argv = [
        zenity_bin or "zenity",
        "--question",
        "--title=openKylin Plan-Confirm 安全确认",
        f"--text={_format_plan_summary(plan)}\n\n确认签发单次执行回执吗？",
        "--ok-label=确认批准",
        "--cancel-label=拒绝取消",
        "--no-markup",
    ]
    stderr_text = ""
    try:
        if zenity_runner is not None:
            res = zenity_runner(argv)
            if isinstance(res, tuple):
                rc, stderr_text = int(res[0]), str(res[1] or "")
            else:
                rc = int(res)
        else:
            proc = subprocess.run(
                argv,
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=180,
                check=False,
            )
            rc = proc.returncode
            stderr_text = proc.stderr or ""
    except subprocess.TimeoutExpired as exc:
        raise PlanConfirmError("E_CONFIRMATION_TIMEOUT", "图形确认弹窗等待超时，未签发回执", exit_code=4) from exc
    except OSError as exc:
        raise PlanConfirmError(
            "E_HOST_GATE_UNAVAILABLE",
            f"启动图形确认弹窗失败：{sanitize_text(str(exc), max_len=160)}",
            exit_code=4,
        ) from exc

    if rc == 0:
        return True, "host-zenity-gui"
    if rc == 1:
        return False, "host-zenity-gui"
    if rc == 5:
        raise PlanConfirmError("E_CONFIRMATION_TIMEOUT", "图形确认弹窗超时未响应，未签发回执", exit_code=4)

    detail = sanitize_text(stderr_text.strip(), max_len=160)
    suffix = f"：{detail}" if detail else ""
    raise PlanConfirmError(
        "E_HOST_GATE_UNAVAILABLE",
        f"图形确认弹窗异常退出（exit={rc}），未签发回执{suffix}",
        exit_code=4,
    )


def _confirm_via_tty(
    plan: dict[str, Any],
    *,
    input_fn: Callable[[str], str] = input,
    is_tty: Optional[bool] = None,
) -> tuple[bool, str]:
    tty_ok = (sys.stdin.isatty() and sys.stdout.isatty()) if is_tty is None else is_tty
    if not tty_ok:
        raise PlanConfirmError(
            "E_HOST_GATE_UNAVAILABLE",
            "当前为非交互环境且无法拉起图形确认窗，拒绝静默签发确认回执",
            exit_code=4,
        )
    expected = f"CONFIRM {plan['action']} {plan['target']}"
    prompt = (
        f"[Host-Approver]\n{_format_plan_summary(plan)}\n"
        f"请输入 `{expected}` 签发单次确认回执，其他输入将取消: "
    )
    try:
        answer = input_fn(prompt).strip()
    except (EOFError, KeyboardInterrupt) as exc:
        raise PlanConfirmError("E_CONFIRMATION_REQUIRED", "操作者取消了回执签发", exit_code=4) from exc
    if answer != expected:
        return False, "host-tty-operator"
    return True, "host-tty-operator"


def handle_init_secret(args: argparse.Namespace) -> tuple[int, dict[str, Any]]:
    _check_bypass(args)
    target = Path(args.secret_file).expanduser()
    secret_hex = secrets.token_hex(32).encode("ascii")
    _write_secret_file(target, secret_hex, overwrite=bool(args.rotate))
    return 0, {
        "skill": SKILL_NAME,
        "component": "host_approver",
        "action": "init-secret",
        "status": "ok",
        "data": {
            "secret_file": str(target),
            "permissions": "0600",
            "key_bytes": len(secret_hex),
            "env_var": ENV_CONFIRM_SECRET_FILE,
            "usage_hint": f"export {ENV_CONFIRM_SECRET_FILE}={shlex.quote(str(target))}",
            "security_note": (
                "生产部署时请将密钥文件保存在独立宿主进程可读、Agent shell/文件工具不可读的隔离路径，"
                "防止同 UID 下被提示词注入的 Agent 直接读取密钥。"
            ),
        },
        "errors": [],
    }


def handle_approve(
    args: argparse.Namespace,
    policy: dict[str, Any],
    *,
    now_fn: Optional[Callable[[], Any]] = None,
    input_fn: Callable[[str], str] = input,
    is_tty: Optional[bool] = None,
    zenity_runner: Optional[Callable[[list[str]], Union[int, tuple[int, str]]]] = None,
) -> tuple[int, dict[str, Any]]:
    _check_bypass(args)
    if not isinstance(args.plan_id, str) or not PLAN_ID_RE.fullmatch(args.plan_id):
        raise SkillError("E_INVALID_ARGUMENT", "plan_id 必须是 32 位小写十六进制字符串", exit_code=2)

    secret = load_host_secret(args.secret_file)
    if secret is None or len(secret) < MIN_SECRET_BYTES:
        raise PlanConfirmError(
            "E_HOST_GATE_MISCONFIGURED",
            f"未提供有效宿主确认密钥（请通过 --secret-file 或 {ENV_CONFIRM_SECRET_FILE} 指定 0600 密钥文件）",
            exit_code=4,
        )

    store = PlanStore(resolve_state_dir(policy), max_stored_nonces=int(policy.get("max_stored_nonces", 500)))
    plan = store.load_plan(args.plan_id)
    store.check_pending_and_fresh(plan, now_fn=now_fn)

    ui_mode = args.ui
    if ui_mode == "zenity":
        approved, default_approver = _confirm_via_zenity(plan, zenity_runner=zenity_runner)
    elif ui_mode == "tty":
        approved, default_approver = _confirm_via_tty(plan, input_fn=input_fn, is_tty=is_tty)
    else:
        # auto: 若存在桌面显示环境且安装 zenity 则优先桌面确认窗，否则走真实 TTY 确认短语
        has_gui = zenity_runner is not None or (
            bool(os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY"))
            and shutil.which("zenity", path=SAFE_GUI_PATH) is not None
        )
        if has_gui:
            approved, default_approver = _confirm_via_zenity(plan, zenity_runner=zenity_runner)
        else:
            approved, default_approver = _confirm_via_tty(plan, input_fn=input_fn, is_tty=is_tty)

    if not approved:
        raise PlanConfirmError("E_CONFIRMATION_REQUIRED", "人工审核拒绝或未输入精确确认短语，未签发回执", exit_code=4)

    # 人工确认等待后复检一次计划仍处于有效期内，防止超时签发过期回执
    plan = store.load_plan(args.plan_id)
    store.check_pending_and_fresh(plan, now_fn=now_fn)

    approver_name = sanitize_text(args.approver or default_approver, max_len=64) or default_approver
    receipt = issue_host_receipt(
        plan["plan_id"],
        plan["plan_digest"],
        secret,
        approver=approver_name,
        approved_at=utc_now(now_fn),
    )

    out_path = (
        Path(args.out).expanduser()
        if args.out
        else resolve_state_dir(policy) / "receipts" / f"{plan['plan_id']}.receipt.json"
    )
    _atomic_write_json(out_path, receipt)

    return 0, {
        "skill": SKILL_NAME,
        "component": "host_approver",
        "action": "approve",
        "status": "approved",
        "data": {
            "plan_id": plan["plan_id"],
            "target": plan["target"],
            "scope": plan["scope"],
            "mutation": plan["action"],
            "approver": approver_name,
            "approved_at": receipt["approved_at"],
            "receipt_file": str(out_path),
            "next_command": (
                f"python3 scripts/main.py execute --plan-id {plan['plan_id']} "
                f"--receipt {shlex.quote(str(out_path))}"
            ),
        },
        "errors": [],
    }


def create_parser() -> StrictApproverParser:
    parser = StrictApproverParser(
        description="linux-systemd 宿主侧参考确认门禁签发器（仅限人类操作者或独立可信宿主调用）",
        allow_abbrev=False,
    )
    _add_bypass_trap_flags(parser)
    sub = parser.add_subparsers(dest="subcommand", required=True)

    p_init = sub.add_parser("init-secret", help="生成 0600 权限的 32 字节宿主 HMAC 确认密钥", allow_abbrev=False)
    p_init.add_argument("--secret-file", required=True, help="密钥输出文件路径（自动设为 0600）")
    p_init.add_argument("--rotate", action="store_true", help="显式覆盖轮换已有密钥文件")
    _add_bypass_trap_flags(p_init, prefix="sub_")

    p_app = sub.add_parser("approve", help="经人工终端/桌面弹窗确认后签发单次 HMAC 回执", allow_abbrev=False)
    p_app.add_argument("--plan-id", required=True, help="待批准的 32 位 plan_id")
    p_app.add_argument("--secret-file", help=f"宿主密钥文件路径（默认读取环境变量 {ENV_CONFIRM_SECRET_FILE}）")
    p_app.add_argument("--out", help="回执 JSON 输出路径（默认落盘于 state_dir/receipts/<plan_id>.receipt.json）")
    p_app.add_argument("--ui", choices=("auto", "tty", "zenity"), default="auto", help="人工确认交互方式")
    p_app.add_argument("--approver", help="审计记录中的审批人标识")
    _add_bypass_trap_flags(p_app, prefix="sub_")

    return parser


def dispatch(
    argv: Optional[list[str]] = None,
    *,
    policy: Optional[dict[str, Any]] = None,
    now_fn: Optional[Callable[[], Any]] = None,
    input_fn: Callable[[str], str] = input,
    is_tty: Optional[bool] = None,
    zenity_runner: Optional[Callable[[list[str]], Union[int, tuple[int, str]]]] = None,
) -> tuple[int, dict[str, Any]]:
    action: Optional[str] = None
    try:
        parser = create_parser()
        args = parser.parse_args(argv)
        action = getattr(args, "subcommand", None)
        _check_bypass(args)
        if action == "init-secret":
            return handle_init_secret(args)
        if action == "approve":
            active_policy = policy if policy is not None else load_policy()
            return handle_approve(
                args,
                active_policy,
                now_fn=now_fn,
                input_fn=input_fn,
                is_tty=is_tty,
                zenity_runner=zenity_runner,
            )
        raise SkillError("E_INVALID_ARGUMENT", f"不支持的子命令: {action}", exit_code=2)
    except SkillError as exc:
        return exc.exit_code, {
            "skill": SKILL_NAME,
            "component": "host_approver",
            "action": action,
            "status": "error",
            "data": {},
            "errors": [{"code": exc.code, "message": str(exc)}],
        }
    except PlanConfirmError as exc:
        return exc.exit_code, {
            "skill": SKILL_NAME,
            "component": "host_approver",
            "action": action,
            "status": "error",
            "data": {},
            "errors": [{"code": exc.code, "message": str(exc)}],
        }


def main(argv: Optional[list[str]] = None) -> int:
    code, payload = dispatch(argv)
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return code


if __name__ == "__main__":
    raise SystemExit(main())
