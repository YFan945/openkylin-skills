"""宿主侧参考确认门禁签发器（host_approver.py）安全与闭环测试。"""

from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import shlex
import stat
import subprocess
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

    def test_zenity_runtime_error_and_timeout_return_structured_errors(self):
        host_approver.dispatch(["init-secret", "--secret-file", str(self.secret_file)])
        runner = ScriptedRunner([{"rc": 0, "stdout": make_show_stdout("demo.service")}])
        _, plan_rep = systemd_main.dispatch(
            ["plan", "stop", "--unit", "demo.service"],
            runner=runner,
            now_fn=lambda: self.base_time,
        )
        plan_id = plan_rep["data"]["plan"]["plan_id"]

        # 1. zenity 显示连接失败（非 0/1/5 退出码）不得误报为用户拒绝
        code_err, res_err = host_approver.dispatch(
            ["approve", "--plan-id", plan_id, "--ui", "zenity"],
            now_fn=lambda: self.base_time + timedelta(seconds=2),
            zenity_runner=lambda _argv: (255, "Gtk-WARNING: cannot open display"),
        )
        self.assertEqual(code_err, 4, res_err)
        self.assertEqual(res_err["errors"][0]["code"], "E_HOST_GATE_UNAVAILABLE")
        self.assertIn("cannot open display", res_err["errors"][0]["message"])

        # 2. zenity 退出码 5 或 subprocess.TimeoutExpired 必须返回结构化 E_CONFIRMATION_TIMEOUT
        code_to5, res_to5 = host_approver.dispatch(
            ["approve", "--plan-id", plan_id, "--ui", "zenity"],
            now_fn=lambda: self.base_time + timedelta(seconds=3),
            zenity_runner=lambda _argv: 5,
        )
        self.assertEqual(code_to5, 4, res_to5)
        self.assertEqual(res_to5["errors"][0]["code"], "E_CONFIRMATION_TIMEOUT")

        def raise_timeout(_argv):
            raise subprocess.TimeoutExpired(cmd="zenity", timeout=180)

        code_to_exc, res_to_exc = host_approver.dispatch(
            ["approve", "--plan-id", plan_id, "--ui", "zenity"],
            now_fn=lambda: self.base_time + timedelta(seconds=4),
            zenity_runner=raise_timeout,
        )
        self.assertEqual(code_to_exc, 4, res_to_exc)
        self.assertEqual(res_to_exc["errors"][0]["code"], "E_CONFIRMATION_TIMEOUT")

    def test_existing_parent_dir_not_chmodded_and_spaced_paths_are_shell_quoted(self):
        # 1. 在已存在的目录写入密钥和回执时，绝不能 chmod 该已有目录；新建子目录则设 0700
        existing_shared_dir = Path(self.tmpdir.name) / "shared dir with space"
        existing_shared_dir.mkdir(parents=True, exist_ok=True)
        spaced_secret = existing_shared_dir / "my host.key"
        spaced_receipt = existing_shared_dir / "my receipt.json"

        chmod_calls = []
        real_chmod = os.chmod

        def spy_chmod(path, mode):
            chmod_calls.append((Path(path), mode))
            if os.name == "posix":
                real_chmod(path, mode)

        with (
            mock.patch.object(pc, "_is_posix", return_value=True),
            mock.patch.object(host_approver, "_is_posix", return_value=True),
            mock.patch.object(pc.os, "chmod", side_effect=spy_chmod),
            mock.patch.object(host_approver.os, "chmod", side_effect=spy_chmod),
        ):
            code_init, init_res = host_approver.dispatch(["init-secret", "--secret-file", str(spaced_secret)])
            self.assertEqual(code_init, 0, init_res)
            self.assertNotIn(existing_shared_dir, [p for p, _ in chmod_calls])
            self.assertIn((spaced_secret, 0o600), chmod_calls)

            # 检查 usage_hint 对含空格路径正确加引号
            usage_tokens = shlex.split(init_res["data"]["usage_hint"])
            self.assertEqual(usage_tokens, ["export", f"{pc.ENV_CONFIRM_SECRET_FILE}={spaced_secret}"])

            chmod_calls.clear()
            runner = ScriptedRunner([{"rc": 0, "stdout": make_show_stdout("demo.service")}])
            _, plan_rep = systemd_main.dispatch(
                ["plan", "restart", "--unit", "demo.service"],
                runner=runner,
                now_fn=lambda: self.base_time,
            )
            plan_id = plan_rep["data"]["plan"]["plan_id"]
            code_app, app_res = host_approver.dispatch(
                [
                    "approve",
                    "--plan-id",
                    plan_id,
                    "--secret-file",
                    str(spaced_secret),
                    "--out",
                    str(spaced_receipt),
                    "--ui",
                    "tty",
                ],
                now_fn=lambda: self.base_time + timedelta(seconds=5),
                input_fn=lambda _: "CONFIRM restart demo.service",
                is_tty=True,
            )
            self.assertEqual(code_app, 0, app_res)
            self.assertNotIn(existing_shared_dir, [p for p, _ in chmod_calls])

            # 检查 next_command 对含空格回执路径正确加引号
            next_tokens = shlex.split(app_res["data"]["next_command"])
            self.assertEqual(
                next_tokens,
                ["python3", "scripts/main.py", "execute", "--plan-id", plan_id, "--receipt", str(spaced_receipt)],
            )

            # 2. 对尚不存在的新目录，新建时应设为 0700
            chmod_calls.clear()
            new_nested_dir = existing_shared_dir / "brand_new_subdir"
            new_secret = new_nested_dir / "k.key"
            code_new, new_res = host_approver.dispatch(["init-secret", "--secret-file", str(new_secret)])
            self.assertEqual(code_new, 0, new_res)
            self.assertNotIn(existing_shared_dir, [p for p, _ in chmod_calls])
            self.assertIn((new_nested_dir, 0o700), chmod_calls)
            self.assertIn((new_secret, 0o600), chmod_calls)


if __name__ == "__main__":
    unittest.main()
