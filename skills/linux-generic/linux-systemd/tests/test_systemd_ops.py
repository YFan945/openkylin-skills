"""systemd 只读采集、四步受控变更、回读核验与异常降级测试。"""

from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

SCRIPTS_DIR = Path(__file__).resolve().parents[1] / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import main as systemd_main  # noqa: E402
import plan_confirm as pc  # noqa: E402
from systemd_ops import CommandResult  # noqa: E402


def make_show_stdout(
    unit="demo.service",
    *,
    names=None,
    load="loaded",
    active="active",
    sub="running",
    unit_file="enabled",
    pid=1234,
    inv="11112222333344445555666677778888",
    restarts=0,
    need_reload="no",
    result="success",
    exec_status=0,
    can_reload="yes",
    service_type="simple",
    remain_after_exit="no",
):
    names_str = names if names is not None else unit
    lines = [
        f"Id={unit}",
        f"Names={names_str}",
        f"Description=Demo Service {unit}",
        f"LoadState={load}",
        f"ActiveState={active}",
        f"SubState={sub}",
        f"UnitFileState={unit_file}",
        f"MainPID={pid}",
        "ExecMainCode=1",
        f"ExecMainStatus={exec_status}",
        f"InvocationID={inv}",
        f"NRestarts={restarts}",
        f"NeedDaemonReload={need_reload}",
        f"FragmentPath=/home/user/.config/systemd/user/{unit}",
        "ActiveEnterTimestamp=Sat 2026-12-05 10:00:00 CST",
        "ActiveEnterTimestampMonotonic=1000000",
        f"Result={result}",
        "MemoryCurrent=4096000",
        f"CanReload={can_reload}",
        f"Type={service_type}",
        f"RemainAfterExit={remain_after_exit}",
    ]
    return "\n".join(lines) + "\n"


class ScriptedRunner:
    """按调用顺序回放合成的 systemctl 命令结果，并记录真实 argv。"""

    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []

    def __call__(self, argv, *, scope="user", timeout=10, max_bytes=262144):
        self.calls.append({"argv": list(argv), "scope": scope, "timeout": timeout})
        if not self.responses:
            raise AssertionError(f"未预期的命令调用: {argv}")
        resp = self.responses.pop(0)
        return CommandResult(
            argv=list(argv),
            returncode=resp.get("rc", 0),
            stdout=resp.get("stdout", ""),
            stderr=resp.get("stderr", ""),
            duration_ms=resp.get("duration_ms", 12),
            timed_out=resp.get("timed_out", False),
            output_limited=resp.get("output_limited", False),
        )


class SystemdOpsTests(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.state_dir = Path(self.tmpdir.name) / "state"
        self.secret = b"openkylin-host-gate-key-for-tests!"
        self.secret_file = Path(self.tmpdir.name) / "confirm.secret"
        self.secret_file.write_bytes(self.secret)
        if os.name == "posix":
            os.chmod(self.secret_file, 0o600)
        self.base_time = datetime(2026, 12, 5, 10, 0, 0, tzinfo=timezone.utc)
        self.env_patch = mock.patch.dict(
            os.environ,
            {
                pc.ENV_STATE_DIR: str(self.state_dir),
                pc.ENV_CONFIRM_SECRET_FILE: str(self.secret_file),
            },
        )
        self.env_patch.start()
        self.platform_patch = mock.patch.object(systemd_main.sys, "platform", "linux")
        self.platform_patch.start()

    def tearDown(self):
        self.platform_patch.stop()
        self.env_patch.stop()
        self.tmpdir.cleanup()

    def test_status_failed_service_recommends_log_analysis(self):
        runner = ScriptedRunner([
            {
                "rc": 0,
                "stdout": make_show_stdout(
                    "broken.service",
                    active="failed",
                    sub="failed",
                    pid=0,
                    restarts=4,
                    need_reload="yes",
                    result="exit-code",
                    exec_status=1,
                ),
            }
        ])
        code, report = systemd_main.dispatch(["status", "--unit", "broken", "--scope", "user"], runner=runner)
        self.assertEqual(code, 0)
        self.assertEqual(report["status"], "ok")
        self.assertEqual(report["data"]["service"]["unit"], "broken.service")
        self.assertEqual(report["diagnosis"]["status"], "attention")
        codes = {f["code"] for f in report["diagnosis"]["findings"]}
        self.assertIn("SERVICE_FAILED", codes)
        self.assertIn("NEED_DAEMON_RELOAD", codes)
        self.assertIn("FREQUENT_RESTARTS", codes)
        self.assertTrue(any(f.get("suggested_skill") == "linux-log-analysis" for f in report["diagnosis"]["findings"]))

    def test_list_services_json_and_plain_fallback(self):
        json_rows = json.dumps([
            {"unit": "app-a.service", "load": "loaded", "active": "active", "sub": "running", "description": "App A"},
            {"unit": "app-b.service", "load": "loaded", "active": "failed", "sub": "failed", "description": "App B"},
        ])
        runner = ScriptedRunner([{"rc": 0, "stdout": json_rows}])
        code, report = systemd_main.dispatch(["list", "--scope", "user", "--limit", "1"], runner=runner)
        self.assertEqual(code, 0)
        self.assertEqual(report["data"]["format_used"], "json")
        self.assertEqual(report["data"]["total_matched"], 2)
        self.assertEqual(report["data"]["returned_count"], 1)
        self.assertTrue(report["data"]["truncated"])
        self.assertEqual(report["data"]["failed_count"], 1)
        self.assertEqual(report["diagnosis"]["status"], "attention")

        # 旧版 systemd 不支持 --output=json 时自动回退到 --plain
        plain_out = (
            "app-a.service loaded active running App A daemon\n"
            "app-c.service loaded inactive dead App C daemon\n"
        )
        fallback_runner = ScriptedRunner([
            {"rc": 1, "stderr": "systemctl: unrecognized option '--output=json'"},
            {"rc": 0, "stdout": plain_out},
        ])
        code2, report2 = systemd_main.dispatch(["list", "--scope", "user"], runner=fallback_runner)
        self.assertEqual(code2, 0)
        self.assertEqual(report2["data"]["format_used"], "plain")
        self.assertEqual(report2["data"]["total_matched"], 2)
        self.assertEqual(len(fallback_runner.calls), 2)

    def test_full_plan_confirm_execute_readback_flow_succeeds(self):
        pre_stdout = make_show_stdout("demo.service", pid=1001, inv="11111111111111111111111111111111")
        post_stdout = make_show_stdout("demo.service", pid=2002, inv="22222222222222222222222222222222")
        runner = ScriptedRunner([
            {"rc": 0, "stdout": pre_stdout},   # 1. plan snapshot
            {"rc": 0, "stdout": pre_stdout},   # 2. execute pre-recheck (no drift)
            {"rc": 0, "stdout": ""},           # 3. execute systemctl restart
            {"rc": 0, "stdout": post_stdout},  # 4. post-execute readback
        ])

        code_p, plan_report = systemd_main.dispatch(
            ["plan", "restart", "--unit", "demo.service", "--scope", "user", "--ttl", "180"],
            runner=runner,
            now_fn=lambda: self.base_time,
        )
        self.assertEqual(code_p, 0, plan_report)
        self.assertEqual(plan_report["status"], "planned")
        plan = plan_report["data"]["plan"]
        self.assertTrue(plan["host_confirmation_available"])
        self.assertEqual(plan["execution_mode"], "host_confirmed_execute")

        receipt = pc.issue_host_receipt(
            plan["plan_id"],
            plan["plan_digest"],
            self.secret,
            approver="kylinbot-ui",
            approved_at=self.base_time + timedelta(seconds=5),
        )
        code_e, exec_report = systemd_main.dispatch(
            ["execute", "--plan-id", plan["plan_id"], "--receipt-json", json.dumps(receipt)],
            runner=runner,
            now_fn=lambda: self.base_time + timedelta(seconds=10),
        )
        self.assertEqual(code_e, 0, exec_report)
        self.assertEqual(exec_report["status"], "completed")
        self.assertTrue(exec_report["data"]["readback_verified"])
        self.assertEqual(exec_report["data"]["post_service_state"]["main_pid"], 2002)
        self.assertIn("--no-ask-password", runner.calls[2]["argv"])

        # 同一 plan_id 二次执行必须被单次消费防线拒绝
        code_replay, replay_report = systemd_main.dispatch(
            ["execute", "--plan-id", plan["plan_id"], "--receipt-json", json.dumps(receipt)],
            runner=runner,
            now_fn=lambda: self.base_time + timedelta(seconds=12),
        )
        self.assertEqual(code_replay, 4)
        self.assertEqual(replay_report["errors"][0]["code"], "E_PLAN_ALREADY_USED")

    def test_execute_aborts_on_toctou_state_drift(self):
        pre_stdout = make_show_stdout("demo.service", pid=1001, inv="aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa")
        drifted_stdout = make_show_stdout("demo.service", pid=5555, inv="bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb")
        runner = ScriptedRunner([
            {"rc": 0, "stdout": pre_stdout},     # plan
            {"rc": 0, "stdout": drifted_stdout}, # pre-execute recheck -> DRIFT!
        ])

        code_p, plan_report = systemd_main.dispatch(
            ["plan", "restart", "--unit", "demo.service"],
            runner=runner,
            now_fn=lambda: self.base_time,
        )
        self.assertEqual(code_p, 0)
        plan = plan_report["data"]["plan"]
        receipt = pc.issue_host_receipt(
            plan["plan_id"],
            plan["plan_digest"],
            self.secret,
            approved_at=self.base_time + timedelta(seconds=2),
        )

        code_e, exec_report = systemd_main.dispatch(
            ["execute", "--plan-id", plan["plan_id"], "--receipt-json", json.dumps(receipt)],
            runner=runner,
            now_fn=lambda: self.base_time + timedelta(seconds=5),
        )
        self.assertEqual(code_e, 5)
        self.assertEqual(exec_report["errors"][0]["code"], "E_STATE_DRIFT")
        # 绝不能真正调用 systemctl restart（仅发生了 2 次 show）
        self.assertEqual(len(runner.calls), 2)

    def test_execute_reports_partial_when_readback_fails_or_invocation_unchanged(self):
        pre_stdout = make_show_stdout("flaky.service", active="active", pid=1001, inv="11111111111111111111111111111111")
        post_failed = make_show_stdout("flaky.service", active="failed", sub="failed", pid=0, inv="22222222222222222222222222222222", result="exit-code", exec_status=1)
        runner = ScriptedRunner([
            {"rc": 0, "stdout": pre_stdout},
            {"rc": 0, "stdout": pre_stdout},
            {"rc": 0, "stdout": ""},
            {"rc": 0, "stdout": post_failed},
        ])
        _, plan_report = systemd_main.dispatch(
            ["plan", "restart", "--unit", "flaky.service"],
            runner=runner,
            now_fn=lambda: self.base_time,
        )
        plan = plan_report["data"]["plan"]
        receipt = pc.issue_host_receipt(
            plan["plan_id"], plan["plan_digest"], self.secret, approved_at=self.base_time + timedelta(seconds=2)
        )
        code_e, exec_report = systemd_main.dispatch(
            ["execute", "--plan-id", plan["plan_id"], "--receipt-json", json.dumps(receipt)],
            runner=runner,
            now_fn=lambda: self.base_time + timedelta(seconds=4),
        )
        self.assertEqual(code_e, 1)
        self.assertEqual(exec_report["status"], "partial")
        self.assertFalse(exec_report["data"]["readback_verified"])
        self.assertEqual(exec_report["diagnosis"]["status"], "attention")

    def test_execute_without_receipt_or_tty_returns_host_gate_unavailable(self):
        pre_stdout = make_show_stdout("demo.service")
        runner = ScriptedRunner([{"rc": 0, "stdout": pre_stdout}])
        _, plan_report = systemd_main.dispatch(
            ["plan", "stop", "--unit", "demo.service"],
            runner=runner,
            now_fn=lambda: self.base_time,
        )
        plan = plan_report["data"]["plan"]
        code_e, exec_report = systemd_main.dispatch(
            ["execute", "--plan-id", plan["plan_id"]],
            runner=runner,
            now_fn=lambda: self.base_time + timedelta(seconds=5),
            is_tty=False,
        )
        self.assertEqual(code_e, 4)
        self.assertEqual(exec_report["errors"][0]["code"], "E_HOST_GATE_UNAVAILABLE")
        self.assertIn("manual_command", exec_report["errors"][0]["details"])

    def test_interactive_tty_requires_exact_confirmation_phrase(self):
        pre_stdout = make_show_stdout("demo.service", active="inactive", sub="dead", pid=0, inv="")
        post_stdout = make_show_stdout("demo.service", active="active", sub="running", pid=3333, inv="99999999999999999999999999999999")
        runner = ScriptedRunner([
            {"rc": 0, "stdout": pre_stdout},
            {"rc": 0, "stdout": pre_stdout},
            {"rc": 0, "stdout": ""},
            {"rc": 0, "stdout": post_stdout},
        ])
        _, plan_report = systemd_main.dispatch(
            ["plan", "start", "--unit", "demo.service"],
            runner=runner,
            now_fn=lambda: self.base_time,
        )
        plan = plan_report["data"]["plan"]

        # 仅输入 "y" 必须被拒绝，且计划仍保持 pending
        code_bad, bad_report = systemd_main.dispatch(
            ["execute", "--plan-id", plan["plan_id"], "--interactive"],
            runner=runner,
            now_fn=lambda: self.base_time + timedelta(seconds=3),
            input_fn=lambda _: "y",
            is_tty=True,
        )
        self.assertEqual(code_bad, 4)
        self.assertEqual(bad_report["errors"][0]["code"], "E_CONFIRMATION_REQUIRED")

        # 输入精确短语 `CONFIRM start demo.service` 后通过
        code_ok, ok_report = systemd_main.dispatch(
            ["execute", "--plan-id", plan["plan_id"], "--interactive"],
            runner=runner,
            now_fn=lambda: self.base_time + timedelta(seconds=5),
            input_fn=lambda _: "CONFIRM start demo.service",
            is_tty=True,
        )
        self.assertEqual(code_ok, 0, ok_report)
        self.assertEqual(ok_report["status"], "completed")
        self.assertEqual(ok_report["data"]["confirmation"]["channel"], "interactive_tty")

    def test_reload_rejected_when_unit_cannot_reload(self):
        runner = ScriptedRunner([
            {"rc": 0, "stdout": make_show_stdout("noreload.service", can_reload="no")}
        ])
        code, report = systemd_main.dispatch(["plan", "reload", "--unit", "noreload.service"], runner=runner)
        self.assertEqual(code, 2)
        self.assertEqual(report["errors"][0]["code"], "E_ACTION_NOT_SUPPORTED")

    def test_permission_denied_and_user_bus_and_timeout_classification(self):
        # 1. Polkit / 权限不足（不静默提权，退出码 5）
        pre_stdout = make_show_stdout("allowed-app.service")
        policy = dict(systemd_main.DEFAULT_POLICY)
        policy["system_unit_allowlist"] = ["allowed-app.service"]
        runner_perm = ScriptedRunner([
            {"rc": 0, "stdout": pre_stdout},
            {"rc": 0, "stdout": pre_stdout},
            {"rc": 1, "stderr": "Failed to restart allowed-app.service: Interactive authentication required."},
        ])
        _, plan_rep = systemd_main.dispatch(
            ["plan", "restart", "--unit", "allowed-app.service", "--scope", "system"],
            policy=policy,
            runner=runner_perm,
            now_fn=lambda: self.base_time,
        )
        plan = plan_rep["data"]["plan"]
        receipt = pc.issue_host_receipt(
            plan["plan_id"], plan["plan_digest"], self.secret, approved_at=self.base_time + timedelta(seconds=1)
        )
        code_perm, rep_perm = systemd_main.dispatch(
            ["execute", "--plan-id", plan["plan_id"], "--receipt-json", json.dumps(receipt)],
            policy=policy,
            runner=runner_perm,
            now_fn=lambda: self.base_time + timedelta(seconds=2),
        )
        self.assertEqual(code_perm, 5)
        self.assertEqual(rep_perm["errors"][0]["code"], "E_PERMISSION_DENIED")

        # 2. 用户总线不可用
        runner_bus = ScriptedRunner([
            {"rc": 1, "stderr": "Failed to connect to bus: $DBUS_SESSION_BUS_ADDRESS and $XDG_RUNTIME_DIR not defined"}
        ])
        code_bus, rep_bus = systemd_main.dispatch(["status", "--unit", "demo.service", "--scope", "user"], runner=runner_bus)
        self.assertEqual(code_bus, 1)
        self.assertEqual(rep_bus["errors"][0]["code"], "E_USER_BUS_UNAVAILABLE")

        # 3. 命令超时与输出超限
        runner_to = ScriptedRunner([{"rc": None, "timed_out": True}])
        code_to, rep_to = systemd_main.dispatch(["status", "--unit", "demo.service"], runner=runner_to)
        self.assertEqual(code_to, 1)
        self.assertEqual(rep_to["errors"][0]["code"], "E_TIMEOUT")

        runner_lim = ScriptedRunner([{"rc": None, "output_limited": True}])
        code_lim, rep_lim = systemd_main.dispatch(["list", "--scope", "user"], runner=runner_lim)
        self.assertEqual(code_lim, 1)
        self.assertEqual(rep_lim["errors"][0]["code"], "E_OUTPUT_LIMIT")

    def test_oneshot_service_start_readback_succeeds_and_receipt_file_works(self):
        pre_stdout = make_show_stdout(
            "oneshot-job.service", active="inactive", sub="dead", pid=0, inv="", service_type="oneshot"
        )
        post_stdout = make_show_stdout(
            "oneshot-job.service",
            active="inactive",
            sub="dead",
            pid=0,
            inv="77777777777777777777777777777777",
            result="success",
            service_type="oneshot",
            remain_after_exit="no",
        )
        runner = ScriptedRunner([
            {"rc": 0, "stdout": pre_stdout},
            {"rc": 0, "stdout": pre_stdout},
            {"rc": 0, "stdout": ""},
            {"rc": 0, "stdout": post_stdout},
        ])
        _, plan_rep = systemd_main.dispatch(
            ["plan", "start", "--unit", "oneshot-job.service"],
            runner=runner,
            now_fn=lambda: self.base_time,
        )
        plan = plan_rep["data"]["plan"]
        receipt = pc.issue_host_receipt(
            plan["plan_id"], plan["plan_digest"], self.secret, approved_at=self.base_time + timedelta(seconds=2)
        )
        receipt_file = Path(self.tmpdir.name) / "receipt.json"
        receipt_file.write_text(json.dumps(receipt), encoding="utf-8")

        code_e, exec_rep = systemd_main.dispatch(
            ["execute", "--plan-id", plan["plan_id"], "--receipt", str(receipt_file)],
            runner=runner,
            now_fn=lambda: self.base_time + timedelta(seconds=4),
        )
        self.assertEqual(code_e, 0, exec_rep)
        self.assertEqual(exec_rep["status"], "completed")
        self.assertTrue(exec_rep["data"]["readback_verified"])

    def test_post_execute_readback_timeout_still_writes_audit_log(self):
        pre_stdout = make_show_stdout("demo.service")
        runner = ScriptedRunner([
            {"rc": 0, "stdout": pre_stdout},
            {"rc": 0, "stdout": pre_stdout},
            {"rc": 0, "stdout": ""},
            {"rc": None, "timed_out": True},
        ])
        _, plan_rep = systemd_main.dispatch(
            ["plan", "restart", "--unit", "demo.service"],
            runner=runner,
            now_fn=lambda: self.base_time,
        )
        plan = plan_rep["data"]["plan"]
        receipt = pc.issue_host_receipt(
            plan["plan_id"], plan["plan_digest"], self.secret, approved_at=self.base_time + timedelta(seconds=2)
        )
        code_e, exec_rep = systemd_main.dispatch(
            ["execute", "--plan-id", plan["plan_id"], "--receipt-json", json.dumps(receipt)],
            runner=runner,
            now_fn=lambda: self.base_time + timedelta(seconds=4),
        )
        self.assertEqual(code_e, 1)
        self.assertEqual(exec_rep["errors"][0]["code"], "E_TIMEOUT")
        audit_lines = (self.state_dir / "audit.jsonl").read_text(encoding="utf-8").splitlines()
        self.assertEqual(len(audit_lines), 2)
        self.assertEqual(json.loads(audit_lines[0])["outcome"], "execution_started")
        self.assertEqual(json.loads(audit_lines[1])["outcome"], "readback_failed")

    def test_verify_host_on_linux_and_inspect_plan_expiration(self):
        runner = ScriptedRunner([
            {"rc": 0, "stdout": "systemd 259 (259-1ok1)\n+PAM +AUDIT\n"},
            {"rc": 0, "stdout": "running\n"},
        ])
        with mock.patch("systemd_ops.shutil.which", return_value="/usr/bin/systemctl"):
            code, rep = systemd_main.dispatch(["verify-host", "--scope", "user"], runner=runner)
        self.assertEqual(code, 0)
        self.assertEqual(rep["data"]["systemd_major"], 259)
        self.assertTrue(rep["data"]["json_list_supported"])
        self.assertEqual(rep["data"]["scope_manager_state"], "running")

        plan_runner = ScriptedRunner([{"rc": 0, "stdout": make_show_stdout("demo.service")}])
        _, plan_rep = systemd_main.dispatch(
            ["plan", "restart", "--unit", "demo.service", "--ttl", "60"],
            runner=plan_runner,
            now_fn=lambda: self.base_time,
        )
        plan_id = plan_rep["data"]["plan"]["plan_id"]
        code_i, insp = systemd_main.dispatch(
            ["inspect-plan", "--plan-id", plan_id],
            now_fn=lambda: self.base_time + timedelta(seconds=90),
        )
        self.assertEqual(code_i, 0)
        self.assertTrue(insp["data"]["is_expired"])

    def test_real_run_command_timeout_and_output_limit(self):
        from systemd_ops import run_command

        res_to = run_command([sys.executable, "-c", "import time; time.sleep(3)"], timeout=1)
        self.assertTrue(res_to.timed_out)

        res_lim = run_command([sys.executable, "-c", "print('A' * 4096)"], timeout=5, max_bytes=128)
        self.assertTrue(res_lim.output_limited)

    def test_alias_pointing_to_protected_unit_is_blocked_at_plan(self):
        # 传入看似无害的别名，但 systemctl show 解析出真实 Id/Names 命中受保护黑名单
        runner_id = ScriptedRunner([
            {
                "rc": 0,
                "stdout": make_show_stdout(
                    "NetworkManager-dispatcher.service",
                    names="NetworkManager-dispatcher.service dbus-org.freedesktop.nm-dispatcher.service",
                ),
            }
        ])
        code1, rep1 = systemd_main.dispatch(
            ["plan", "restart", "--unit", "dbus-org.freedesktop.nm-dispatcher.service", "--scope", "user"],
            runner=runner_id,
            now_fn=lambda: self.base_time,
        )
        self.assertEqual(code1, 5, rep1)
        self.assertEqual(rep1["errors"][0]["code"], "E_PROTECTED_UNIT")

        runner_alias = ScriptedRunner([
            {
                "rc": 0,
                "stdout": make_show_stdout(
                    "custom-wrapper.service",
                    names="custom-wrapper.service ukui-session.service",
                ),
            }
        ])
        code2, rep2 = systemd_main.dispatch(
            ["plan", "stop", "--unit", "custom-wrapper.service", "--scope", "user"],
            runner=runner_alias,
            now_fn=lambda: self.base_time,
        )
        self.assertEqual(code2, 5, rep2)
        self.assertEqual(rep2["errors"][0]["code"], "E_PROTECTED_UNIT")

    def test_interactive_confirmation_runs_outside_lock_and_rechecks_ttl(self):
        pre_stdout = make_show_stdout("demo.service")
        runner = ScriptedRunner([{"rc": 0, "stdout": pre_stdout}])
        _, plan_rep = systemd_main.dispatch(
            ["plan", "restart", "--unit", "demo.service", "--ttl", "60"],
            runner=runner,
            now_fn=lambda: self.base_time,
        )
        plan_id = plan_rep["data"]["plan"]["plan_id"]

        clock = {"now": self.base_time + timedelta(seconds=10)}
        events = []
        orig_lock = pc.PlanStore.exclusive_lock

        from contextlib import contextmanager

        @contextmanager
        def tracked_lock(self_store):
            events.append("lock_enter")
            with orig_lock(self_store):
                yield
            events.append("lock_exit")

        def slow_user_input(_prompt):
            events.append("input_called")
            # 模拟用户在提示处停留超过 TTL（60s）后才键入确认短语
            clock["now"] = self.base_time + timedelta(seconds=120)
            return "CONFIRM restart demo.service"

        with mock.patch.object(pc.PlanStore, "exclusive_lock", tracked_lock):
            code_e, rep_e = systemd_main.dispatch(
                ["execute", "--plan-id", plan_id, "--interactive"],
                runner=runner,
                now_fn=lambda: clock["now"],
                input_fn=slow_user_input,
                is_tty=True,
            )

        self.assertEqual(code_e, 4, rep_e)
        self.assertEqual(rep_e["errors"][0]["code"], "E_PLAN_EXPIRED")
        # 确认 input() 发生在加锁之前，且未触发任何额外 systemctl 命令
        self.assertEqual(events[0], "input_called")
        self.assertIn("lock_enter", events)
        self.assertEqual(len(runner.calls), 1)

    def test_plan_reload_rejects_inactive_and_failed_services(self):
        for bad_state, sub in (("inactive", "dead"), ("failed", "failed")):
            with self.subTest(state=bad_state):
                runner = ScriptedRunner([
                    {
                        "rc": 0,
                        "stdout": make_show_stdout("demo.service", active=bad_state, sub=sub, can_reload="yes"),
                    }
                ])
                code, rep = systemd_main.dispatch(["plan", "reload", "--unit", "demo.service"], runner=runner)
                self.assertEqual(code, 1, rep)
                self.assertEqual(rep["errors"][0]["code"], "E_INVALID_STATE")

    def test_probe_host_environment_uses_safe_path(self):
        from systemd_ops import SAFE_PATH, probe_host_environment

        runner = ScriptedRunner([
            {"rc": 0, "stdout": "systemd 259\n"},
            {"rc": 0, "stdout": "running\n"},
        ])
        with mock.patch("systemd_ops.shutil.which", return_value="/usr/bin/systemctl") as which_mock:
            probe_host_environment(scope="user", runner=runner)
        which_mock.assert_called_once_with("systemctl", path=SAFE_PATH)

    @unittest.skipUnless(os.name == "posix", "POSIX fcntl.flock 并发排他锁测试")
    def test_posix_concurrent_execute_only_consumes_plan_once(self):
        import threading

        pre_stdout = make_show_stdout("demo.service", pid=1001, inv="11111111111111111111111111111111")
        post_stdout = make_show_stdout("demo.service", pid=2002, inv="22222222222222222222222222222222")
        plan_runner = ScriptedRunner([{"rc": 0, "stdout": pre_stdout}])
        _, plan_rep = systemd_main.dispatch(
            ["plan", "restart", "--unit", "demo.service"],
            runner=plan_runner,
            now_fn=lambda: self.base_time,
        )
        plan = plan_rep["data"]["plan"]
        r1 = pc.issue_host_receipt(
            plan["plan_id"], plan["plan_digest"], self.secret, approved_at=self.base_time + timedelta(seconds=2)
        )
        r2 = pc.issue_host_receipt(
            plan["plan_id"], plan["plan_digest"], self.secret, approved_at=self.base_time + timedelta(seconds=2)
        )
        barrier = threading.Barrier(2)
        results = []

        def worker(receipt):
            w_runner = ScriptedRunner([
                {"rc": 0, "stdout": pre_stdout},
                {"rc": 0, "stdout": ""},
                {"rc": 0, "stdout": post_stdout},
            ])
            barrier.wait()
            code, rep = systemd_main.dispatch(
                ["execute", "--plan-id", plan["plan_id"], "--receipt-json", json.dumps(receipt)],
                runner=w_runner,
                now_fn=lambda: self.base_time + timedelta(seconds=5),
            )
            results.append((code, rep))

        t1 = threading.Thread(target=worker, args=(r1,))
        t2 = threading.Thread(target=worker, args=(r2,))
        t1.start()
        t2.start()
        t1.join(timeout=10)
        t2.join(timeout=10)

        codes = sorted(c for c, _ in results)
        self.assertEqual(codes, [0, 4], results)
        err_rep = next(rep for c, rep in results if c == 4)
        self.assertEqual(err_rep["errors"][0]["code"], "E_PLAN_ALREADY_USED")

    def test_plan_reports_idempotent_state_and_canonical_unit_reload_warning(self):
        # 1. 对已 active 的别名服务 plan start：应报 ALREADY_IN_TARGET_STATE 且 NEED_DAEMON_RELOAD 使用规范名
        runner = ScriptedRunner([
            {
                "rc": 0,
                "stdout": make_show_stdout(
                    "real-worker.service",
                    names="real-worker.service alias-worker.service",
                    active="active",
                    sub="running",
                    need_reload="yes",
                ),
            }
        ])
        code, rep = systemd_main.dispatch(
            ["plan", "start", "--unit", "alias-worker.service", "--scope", "user"],
            runner=runner,
            now_fn=lambda: self.base_time,
        )
        self.assertEqual(code, 0, rep)
        findings = rep["diagnosis"]["findings"]
        codes = {f["code"] for f in findings}
        self.assertIn("ALREADY_IN_TARGET_STATE", codes)
        self.assertIn("NEED_DAEMON_RELOAD", codes)
        reload_msg = next(f["message"] for f in findings if f["code"] == "NEED_DAEMON_RELOAD")
        self.assertIn("real-worker.service", reload_msg)

        # 2. 对已 inactive 服务 plan stop：应报 ALREADY_IN_TARGET_STATE
        runner_stop = ScriptedRunner([
            {"rc": 0, "stdout": make_show_stdout("idle.service", active="inactive", sub="dead", pid=0, inv="")}
        ])
        code2, rep2 = systemd_main.dispatch(
            ["plan", "stop", "--unit", "idle.service", "--scope", "user"],
            runner=runner_stop,
            now_fn=lambda: self.base_time,
        )
        self.assertEqual(code2, 0, rep2)
        self.assertIn("ALREADY_IN_TARGET_STATE", {f["code"] for f in rep2["diagnosis"]["findings"]})

    def test_verify_post_condition_oneshot_restart_and_reload_result_and_dynamic_limit_msg(self):
        from systemd_ops import classify_systemctl_failure, list_services, verify_post_condition

        # 1. oneshot restart 若 InvocationID 未变应判 False
        pre_snap = {"active_state": "inactive", "invocation_id": "aaaa1111bbbb2222cccc3333dddd4444", "main_pid": 0}
        post_same = {
            "active_state": "inactive",
            "sub_state": "dead",
            "invocation_id": "aaaa1111bbbb2222cccc3333dddd4444",
            "main_pid": 0,
            "service_type": "oneshot",
            "remain_after_exit": False,
            "result": "success",
        }
        ok1, msg1, _ = verify_post_condition("restart", pre_snap, post_same)
        self.assertFalse(ok1)
        self.assertIn("InvocationID", msg1)

        # 2. reload 后虽仍 active 但 Result=exit-code 应判 False
        post_bad_reload = {
            "active_state": "active",
            "sub_state": "running",
            "invocation_id": "aaaa1111bbbb2222cccc3333dddd4444",
            "main_pid": 1234,
            "service_type": "simple",
            "remain_after_exit": False,
            "result": "exit-code",
        }
        ok2, msg2, _ = verify_post_condition("reload", pre_snap, post_bad_reload)
        self.assertFalse(ok2)
        self.assertIn("Result=exit-code", msg2)

        # 3. classify_systemctl_failure 输出超限文案应反映实际 max_bytes
        lim_res = CommandResult(argv=["systemctl"], returncode=None, stdout="", stderr="", duration_ms=5, output_limited=True)
        err = classify_systemctl_failure(lim_res, "user", max_bytes=65536)
        self.assertIn("64 KiB", str(err))

        # 4. list_services 失败服务超 20 个时标记 failed_units_truncated=True
        many_failed = json.dumps([
            {"unit": f"bad-{i}.service", "load": "loaded", "active": "failed", "sub": "failed", "description": f"Bad {i}"}
            for i in range(25)
        ])
        data, _ = list_services(scope="user", limit=50, runner=ScriptedRunner([{"rc": 0, "stdout": many_failed}]))
        self.assertEqual(data["failed_count"], 25)
        self.assertEqual(len(data["failed_units"]), 20)
        self.assertTrue(data["failed_units_truncated"])

    def test_reload_and_allowlisted_system_unit_positive_flows(self):
        # 1. 真实 reload 正向闭环（含应用侧配置生效诚实边界提示）
        pre_reload = make_show_stdout("reloadable.service", active="active", sub="running", can_reload="yes", result="success")
        runner_reload = ScriptedRunner([
            {"rc": 0, "stdout": pre_reload},
            {"rc": 0, "stdout": pre_reload},
            {"rc": 0, "stdout": ""},
            {"rc": 0, "stdout": pre_reload},
        ])
        code_p, rep_p = systemd_main.dispatch(
            ["plan", "reload", "--unit", "reloadable.service", "--scope", "user"],
            runner=runner_reload,
            now_fn=lambda: self.base_time,
        )
        self.assertEqual(code_p, 0, rep_p)
        plan = rep_p["data"]["plan"]
        receipt = pc.issue_host_receipt(
            plan["plan_id"], plan["plan_digest"], self.secret, approved_at=self.base_time + timedelta(seconds=1)
        )
        code_e, rep_e = systemd_main.dispatch(
            ["execute", "--plan-id", plan["plan_id"], "--receipt-json", json.dumps(receipt)],
            runner=runner_reload,
            now_fn=lambda: self.base_time + timedelta(seconds=3),
        )
        self.assertEqual(code_e, 0, rep_e)
        self.assertTrue(rep_e["data"]["readback_verified"])
        self.assertFalse(rep_e["data"]["readback_check"]["app_config_reload_verified"])
        self.assertIn("应用是否已采用新配置", rep_e["data"]["readback_summary"])

        # 2. 白名单 system 作用域服务正向重启闭环
        policy = dict(systemd_main.DEFAULT_POLICY)
        policy["system_unit_allowlist"] = ["ok-sys-demo.service"]
        pre_sys = make_show_stdout("ok-sys-demo.service", pid=3001, inv="aaaa0000000000000000000000000001")
        post_sys = make_show_stdout("ok-sys-demo.service", pid=3002, inv="bbbb0000000000000000000000000002")
        runner_sys = ScriptedRunner([
            {"rc": 0, "stdout": pre_sys},
            {"rc": 0, "stdout": pre_sys},
            {"rc": 0, "stdout": ""},
            {"rc": 0, "stdout": post_sys},
        ])
        code_sp, rep_sp = systemd_main.dispatch(
            ["plan", "restart", "--unit", "ok-sys-demo.service", "--scope", "system"],
            policy=policy,
            runner=runner_sys,
            now_fn=lambda: self.base_time,
        )
        self.assertEqual(code_sp, 0, rep_sp)
        sys_plan = rep_sp["data"]["plan"]
        self.assertEqual(sys_plan["risk_level"], "high")
        sys_receipt = pc.issue_host_receipt(
            sys_plan["plan_id"], sys_plan["plan_digest"], self.secret, approved_at=self.base_time + timedelta(seconds=2)
        )
        code_se, rep_se = systemd_main.dispatch(
            ["execute", "--plan-id", sys_plan["plan_id"], "--receipt-json", json.dumps(sys_receipt)],
            policy=policy,
            runner=runner_sys,
            now_fn=lambda: self.base_time + timedelta(seconds=4),
        )
        self.assertEqual(code_se, 0, rep_se)
        self.assertEqual(rep_se["status"], "completed")
        self.assertTrue(rep_se["data"]["readback_verified"])
        self.assertIn("--system", runner_sys.calls[2]["argv"])


if __name__ == "__main__":
    unittest.main()
