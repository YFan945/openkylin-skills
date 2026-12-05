"""CLI 契约、入参防线与模型绕过拦截测试。"""

import contextlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import unittest
from unittest import mock

SCRIPTS_DIR = Path(__file__).resolve().parents[1] / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import main as systemd_main  # noqa: E402


class ContractTests(unittest.TestCase):
    def call_cli(self, *args, runner=None):
        code, report = systemd_main.dispatch(list(args), runner=runner or systemd_main.run_command)
        return code, report

    def assert_rejected(self, *args, expected_code="E_INVALID_ARGUMENT", expected_exit=2):
        code, report = self.call_cli(*args)
        self.assertEqual(code, expected_exit, report)
        self.assertEqual(report["status"], "error")
        self.assertEqual(report["skill"], "linux-systemd")
        self.assertEqual(report["errors"][0]["code"], expected_code)

    def test_unit_name_normalization_appends_service_suffix(self):
        self.assertEqual(systemd_main.normalize_unit_name("demo-worker"), "demo-worker.service")
        self.assertEqual(systemd_main.normalize_unit_name("demo@1.service"), "demo@1.service")

    def test_unit_name_rejects_option_and_command_injection(self):
        bad_units = [
            "-a",
            "--root=/tmp",
            "demo.service;id",
            "demo.service|cat",
            "../etc/passwd",
            "demo*.service",
            "demo.socket",
            "multi-user.target",
            "demo@.service",
            "中文.service",
        ]
        for bad in bad_units:
            with self.subTest(unit=bad):
                self.assert_rejected("plan", "restart", "--unit", bad)

    def test_rejects_model_yes_and_force_bypass_flags(self):
        for flag in ("--yes", "-y", "--force", "--auto-approve"):
            with self.subTest(flag=flag):
                self.assert_rejected(
                    "execute",
                    "--plan-id",
                    "a" * 32,
                    flag,
                    expected_code="E_MODEL_BYPASS_REJECTED",
                    expected_exit=2,
                )
        self.assert_rejected(
            "plan",
            "restart",
            "--unit",
            "demo.service",
            "--yes",
            expected_code="E_MODEL_BYPASS_REJECTED",
            expected_exit=2,
        )
        # 父级位置（子命令之前）传入 --yes / --force 也必须被拦截，不得被子解析器默认值覆盖
        self.assert_rejected(
            "--yes",
            "execute",
            "--plan-id",
            "a" * 32,
            expected_code="E_MODEL_BYPASS_REJECTED",
            expected_exit=2,
        )
        self.assert_rejected(
            "--force",
            "plan",
            "restart",
            "--unit",
            "demo.service",
            expected_code="E_MODEL_BYPASS_REJECTED",
            expected_exit=2,
        )

    def test_rejects_invalid_ttl_and_timeout_and_limit(self):
        self.assert_rejected("plan", "restart", "--unit", "demo.service", "--ttl", "10")
        self.assert_rejected("plan", "restart", "--unit", "demo.service", "--ttl", "999")
        self.assert_rejected("status", "--unit", "demo.service", "--timeout", "0")
        self.assert_rejected("status", "--unit", "demo.service", "--timeout", "99")
        self.assert_rejected("list", "--limit", "0")
        self.assert_rejected("list", "--limit", "500")
        self.assert_rejected("list", "--pattern", "-bad*")

    def test_rejects_disallowed_mutation_actions(self):
        for bad_action in ("enable", "disable", "mask", "kill", "daemon-reload"):
            with self.subTest(action=bad_action):
                self.assert_rejected("plan", bad_action, "--unit", "demo.service")

    def test_non_linux_status_returns_unsupported_platform(self):
        with mock.patch.object(systemd_main.sys, "platform", "win32"):
            code, report = self.call_cli("status", "--unit", "demo.service")
        self.assertEqual(code, 3)
        self.assertEqual(report["status"], "error")
        self.assertEqual(report["execution_supported"], False)
        self.assertEqual(report["errors"][0]["code"], "E_UNSUPPORTED_PLATFORM")

    def test_non_linux_verify_host_degrades_honestly(self):
        with mock.patch.object(systemd_main.sys, "platform", "win32"):
            code, report = self.call_cli("verify-host")
        self.assertEqual(code, 0)
        self.assertEqual(report["status"], "partial")
        self.assertEqual(report["data"]["recommended_mode"], "unsupported_platform")
        self.assertEqual(report["diagnosis"]["status"], "attention")

    def test_real_subprocess_cli_emits_single_json_document(self):
        entry = SCRIPTS_DIR / "main.py"
        result = subprocess.run(
            [sys.executable, "-B", str(entry), "verify-host"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            env={**os.environ, "PYTHONUTF8": "1"},
            timeout=10,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        payload = json.loads(result.stdout)
        self.assertEqual(payload["skill"], "linux-systemd")
        self.assertEqual(payload["schema_version"], "0.2")
        self.assertEqual(payload["action"], "verify-host")

    def test_main_prints_json_on_error(self):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = systemd_main.main(["execute", "--plan-id", "bad-id"])
        self.assertEqual(code, 2)
        payload = json.loads(buf.getvalue())
        self.assertEqual(payload["status"], "error")
        self.assertEqual(payload["errors"][0]["code"], "E_INVALID_ARGUMENT")

    def test_corrupted_config_json_fails_closed(self):
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            bad_json = Path(tmp) / "bad.json"
            bad_json.write_text("{broken-json", encoding="utf-8")
            with mock.patch.object(systemd_main, "CONFIG_PATH", bad_json):
                code, report = systemd_main.dispatch(["verify-host"])
            self.assertEqual(code, 5)
            self.assertEqual(report["status"], "error")
            self.assertEqual(report["errors"][0]["code"], "E_CONFIG_INVALID")

            bad_policy = Path(tmp) / "bad_policy.json"
            bad_policy.write_text('{"policy": ["not-a-dict"]}', encoding="utf-8")
            with mock.patch.object(systemd_main, "CONFIG_PATH", bad_policy):
                code2, report2 = systemd_main.dispatch(["verify-host"])
            self.assertEqual(code2, 5)
            self.assertEqual(report2["errors"][0]["code"], "E_CONFIG_INVALID")

    def test_list_accepts_extended_states(self):
        parser = systemd_main.create_parser(systemd_main.DEFAULT_POLICY)
        for st in ("reloading", "dead", "exited"):
            with self.subTest(state=st):
                parsed = parser.parse_args(["list", "--state", st])
                self.assertEqual(parsed.state, st)


if __name__ == "__main__":
    unittest.main()
