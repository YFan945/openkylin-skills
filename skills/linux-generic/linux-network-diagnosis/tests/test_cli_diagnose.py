"""真实 CLI 诊断回归测试。

通过子进程启动 scripts/main.py 执行 diagnose，核对退出码与 JSON 结构。
覆盖：完整诊断、主动探测、非法 --interface、非法 --timeout。
这些用例回答“以后改代码能不能及时发现回归”，在 Linux 上可重复执行。
"""

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import unittest


ENTRY = Path(__file__).resolve().parents[1] / "scripts" / "main.py"


def run_cli(*args, timeout=40):
    """以子进程启动 CLI，返回 (退出码, JSON 报告)。"""
    result = subprocess.run(
        [sys.executable, str(ENTRY), *args],
        capture_output=True, text=True, encoding="utf-8",
        env={**os.environ, "PYTHONUTF8": "1"}, timeout=timeout,
    )
    report = json.loads(result.stdout)
    return result.returncode, report


@unittest.skipUnless(sys.platform.startswith("linux"), "diagnose 只在 Linux 上执行")
class CliDiagnoseTests(unittest.TestCase):
    """通过真实子进程验证 diagnose 的退出码和 JSON 契约。"""

    def test_passive_diagnose_completes_with_valid_contract(self):
        code, report = run_cli("diagnose")
        self.assertEqual(code, 0, report.get("errors"))
        self.assertEqual(report["status"], "completed")
        self.assertEqual(report["action"], "diagnose")
        self.assertTrue(report["execution_supported"])
        self.assertEqual(report["errors"], [])
        # 诊断汇总必须是合法状态机
        self.assertIn(report["diagnosis"]["status"], ("observed", "attention", "unknown"))
        # 7 项检查齐全，且每项都有 id/status/evidence
        ids = [c["id"] for c in report["checks"]]
        self.assertEqual(ids, ["link", "addresses", "routes_ipv4", "routes_ipv6",
                               "dns_configuration", "name_resolution", "icmp"])
        for check in report["checks"]:
            self.assertIn(check["status"], ("ok", "warning", "unknown", "skipped"))
            self.assertIsInstance(check["evidence"], list)
            self.assertIn("candidates", check)
        # 被动模式：两项主动检查必须 skipped
        active = {c["id"]: c for c in report["checks"] if c["active"]}
        self.assertEqual(set(active), {"name_resolution", "icmp"})
        self.assertEqual(active["name_resolution"]["status"], "skipped")
        self.assertEqual(active["icmp"]["status"], "skipped")

    def test_active_target_localhost(self):
        for tool in ("getent", "ping"):
            if not shutil.which(tool, path="/usr/sbin:/usr/bin:/sbin:/bin"):
                self.skipTest(f"localhost 主动探测需要 {tool}")
        code, report = run_cli("diagnose", "--active", "--target", "localhost")
        self.assertEqual(code, 0, report.get("errors"))
        self.assertEqual(report["status"], "completed")
        checks = {c["id"]: c for c in report["checks"]}
        # 名称解析与 ICMP 都应返回 ok，且有证据
        self.assertEqual(checks["name_resolution"]["status"], "ok")
        self.assertEqual(checks["icmp"]["status"], "ok")
        self.assertEqual(checks["icmp"]["evidence"][-1]["data"], {"reply": True})
        self.assertIn("localhost", checks["icmp"]["candidates"][0]["argv"])

    def test_invalid_interface_rejected(self):
        code, report = run_cli("diagnose", "--interface", "eth0;id")
        self.assertEqual(code, 2)
        self.assertEqual(report["status"], "error")
        self.assertEqual(report["errors"][0]["code"], "E_INVALID_ARGUMENT")
        self.assertEqual(report["checks"], [])
        self.assertEqual(report["diagnosis"]["status"], "not_run")

    def test_invalid_timeout_zero_rejected(self):
        code, report = run_cli("diagnose", "--timeout", "0")
        self.assertEqual(code, 2)
        self.assertEqual(report["errors"][0]["code"], "E_INVALID_ARGUMENT")

    def test_invalid_timeout_over_ten_rejected(self):
        code, report = run_cli("diagnose", "--timeout", "11")
        self.assertEqual(code, 2)
        self.assertEqual(report["errors"][0]["code"], "E_INVALID_ARGUMENT")

    def test_invalid_timeout_non_integer_rejected(self):
        code, report = run_cli("diagnose", "--timeout", "abc")
        self.assertEqual(code, 2)
        self.assertEqual(report["errors"][0]["code"], "E_INVALID_ARGUMENT")


if __name__ == "__main__":
    unittest.main()
