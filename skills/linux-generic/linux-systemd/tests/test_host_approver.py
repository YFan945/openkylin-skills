"""宿主侧参考确认门禁签发器（host_approver.py）安全与闭环测试。"""

from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import stat
import sys
import tempfile
import unittest
from unittest import mock

SCRIPTS_DIR = Path(__file__).resolve().parents[1] / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import host_approver  # noqa: E402
import main as systemd_main  # noqa: E402
import plan_confirm as pc  # noqa: E402
from test_systemd_ops import ScriptedRunner, make_show_stdout  # noqa: E402


class HostApproverTests(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.state_dir = Path(self.tmpdir.name) / "state"
        self.secret_file = Path(self.tmpdir.name) / "host_confirm.key"
        self.base_time = datetime(2026, 12, 6, 2, 0, 0, tzinfo=timezone.utc)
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

    def test_init_secret_creates_0600_key_and_refuses_overwrite_without_rotate(self):
        code, res = host_approver.dispatch(["init-secret", "--secret-file", str(self.secret_file)])
        self.assertEqual(code, 0, res)
        self.assertTrue(self.secret_file.is_file())
        self.assertGreaterEqual(len(self.secret_file.read_bytes().strip()), pc.MIN_SECRET_BYTES)
        if os.name == "posix":
            mode = stat.S_IMODE(os.stat(self.secret_file).st_mode)
            self.assertEqual(mode, 0o600)

        code2, res2 = host_approver.dispatch(["init-secret", "--secret-file", str(self.secret_file)])
        self.assertEqual(code2, 2)
        self.assertEqual(res2["errors"][0]["code"], "E_SECRET_ALREADY_EXISTS")

    def test_approve_rejects_bypass_flags_and_non_interactive(self):
        host_approver.dispatch(["init-secret", "--secret-file", str(self.secret_file)])
        for flag in ("--yes", "-y", "--force", "--auto-approve"):
            with self.subTest(flag=flag):
                code, res = host_approver.dispatch(["approve", "--plan-id", "a" * 32, flag])
                self.assertEqual(code, 2, res)
                self.assertEqual(res["errors"][0]["code"], "E_MODEL_BYPASS_REJECTED")

        # 先生成一个真实计划，在无 TTY 且强制 tty 模式下必须拒绝静默签发
        runner = ScriptedRunner([{"rc": 0, "stdout": make_show_stdout("demo.service")}])
        _, plan_rep = systemd_main.dispatch(
            ["plan", "restart", "--unit", "demo.service"],
            runner=runner,
            now_fn=lambda: self.base_time,
        )
        plan_id = plan_rep["data"]["plan"]["plan_id"]
        code_ni, res_ni = host_approver.dispatch(
            ["approve", "--plan-id", plan_id, "--ui", "tty"],
            now_fn=lambda: self.base_time + timedelta(seconds=5),
            is_tty=False,
        )
        self.assertEqual(code_ni, 4, res_ni)
        self.assertEqual(res_ni["errors"][0]["code"], "E_HOST_GATE_UNAVAILABLE")

    def test_full_bridge_tty_approve_to_main_execute_and_readback(self):
        host_approver.dispatch(["init-secret", "--secret-file", str(self.secret_file)])
        pre = make_show_stdout("demo.service", pid=1001, inv="11111111111111111111111111111111")
        post = make_show_stdout("demo.service", pid=2002, inv="22222222222222222222222222222222")
        runner = ScriptedRunner([
            {"rc": 0, "stdout": pre},
            {"rc": 0, "stdout": pre},
            {"rc": 0, "stdout": ""},
            {"rc": 0, "stdout": post},
        ])
        code_p, plan_rep = systemd_main.dispatch(
            ["plan", "restart", "--unit", "demo.service", "--scope", "user"],
            runner=runner,
            now_fn=lambda: self.base_time,
        )
        self.assertEqual(code_p, 0, plan_rep)
        plan = plan_rep["data"]["plan"]
        self.assertTrue(plan["host_confirmation_available"])
        self.assertEqual(plan["execution_mode"], "host_confirmed_execute")

        receipt_out = Path(self.tmpdir.name) / "approved.receipt.json"
        # 输入错误短语时不得签发
        code_bad, bad_res = host_approver.dispatch(
            ["approve", "--plan-id", plan["plan_id"], "--ui", "tty", "--out", str(receipt_out)],
            now_fn=lambda: self.base_time + timedelta(seconds=3),
            input_fn=lambda _: "yes",
            is_tty=True,
        )
        self.assertEqual(code_bad, 4, bad_res)
        self.assertEqual(bad_res["errors"][0]["code"], "E_CONFIRMATION_REQUIRED")
        self.assertFalse(receipt_out.exists())

        # 输入精确短语签发回执，并直接交给 main.py execute --receipt 执行
        code_app, app_res = host_approver.dispatch(
            ["approve", "--plan-id", plan["plan_id"], "--ui", "tty", "--out", str(receipt_out), "--approver", "desktop-ops"],
            now_fn=lambda: self.base_time + timedelta(seconds=5),
            input_fn=lambda _: "CONFIRM restart demo.service",
            is_tty=True,
        )
        self.assertEqual(code_app, 0, app_res)
        self.assertTrue(receipt_out.is_file())

        code_e, exec_rep = systemd_main.dispatch(
            ["execute", "--plan-id", plan["plan_id"], "--receipt", str(receipt_out)],
            runner=runner,
            now_fn=lambda: self.base_time + timedelta(seconds=10),
        )
        self.assertEqual(code_e, 0, exec_rep)
        self.assertEqual(exec_rep["status"], "completed")
        self.assertEqual(exec_rep["data"]["confirmation"]["channel"], "host_hmac_receipt")
        self.assertEqual(exec_rep["data"]["confirmation"]["approver"], "desktop-ops")
        self.assertTrue(exec_rep["data"]["readback_verified"])

    def test_zenity_gui_approve_and_cancel(self):
        host_approver.dispatch(["init-secret", "--secret-file", str(self.secret_file)])
        runner = ScriptedRunner([{"rc": 0, "stdout": make_show_stdout("demo.service")}])
        _, plan_rep = systemd_main.dispatch(
            ["plan", "stop", "--unit", "demo.service"],
            runner=runner,
            now_fn=lambda: self.base_time,
        )
        plan_id = plan_rep["data"]["plan"]["plan_id"]

        # 用户点击取消（zenity 返回 1）
        code_cancel, cancel_res = host_approver.dispatch(
            ["approve", "--plan-id", plan_id, "--ui", "zenity"],
            now_fn=lambda: self.base_time + timedelta(seconds=2),
            zenity_runner=lambda _argv: 1,
        )
        self.assertEqual(code_cancel, 4, cancel_res)
        self.assertEqual(cancel_res["errors"][0]["code"], "E_CONFIRMATION_REQUIRED")

        # 用户点击确认（zenity 返回 0）
        captured_argv = []

        def fake_zenity(argv):
            captured_argv.extend(argv)
            return 0

        code_ok, ok_res = host_approver.dispatch(
            ["approve", "--plan-id", plan_id, "--ui", "zenity"],
            now_fn=lambda: self.base_time + timedelta(seconds=4),
            zenity_runner=fake_zenity,
        )
        self.assertEqual(code_ok, 0, ok_res)
        self.assertEqual(ok_res["data"]["approver"], "host-zenity-gui")
        self.assertIn("--no-markup", captured_argv)
        self.assertTrue(Path(ok_res["data"]["receipt_file"]).is_file())


if __name__ == "__main__":
    unittest.main()
