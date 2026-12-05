"""Linux 真实 systemd 只读集成冒烟测试（零副作用；非 Linux 或非 systemd 环境自动跳过）。"""

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import unittest

SKILL_DIR = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = SKILL_DIR / "scripts"
ENTRY = SCRIPTS_DIR / "main.py"
SAFE_PATH = "/usr/sbin:/usr/bin:/sbin:/bin"


def _has_live_systemd() -> bool:
    if not sys.platform.startswith("linux"):
        return False
    if not shutil.which("systemctl", path=SAFE_PATH):
        return False
    return Path("/run/systemd/system").is_dir()


@unittest.skipUnless(_has_live_systemd(), "需要带运行中 systemd 的 Linux 环境（如 openKylin）")
class LinuxReadonlyIntegrationTests(unittest.TestCase):
    def _run_cli(self, *args: str) -> tuple[int, dict]:
        result = subprocess.run(
            [sys.executable, "-B", str(ENTRY), *args],
            capture_output=True,
            text=True,
            encoding="utf-8",
            env={**os.environ, "PYTHONUTF8": "1"},
            timeout=15,
        )
        payload = json.loads(result.stdout)
        return result.returncode, payload

    def test_real_verify_host_returns_systemd_metadata(self):
        code, report = self._run_cli("verify-host", "--scope", "system")
        self.assertEqual(code, 0, report)
        self.assertEqual(report["skill"], "linux-systemd")
        self.assertTrue(report["data"]["systemctl_available"])
        self.assertIsInstance(report["data"]["systemd_major"], int)
        self.assertGreaterEqual(report["data"]["systemd_major"], 200)

    def test_real_list_system_services_readonly(self):
        code, report = self._run_cli("list", "--scope", "system", "--limit", "5")
        self.assertEqual(code, 0, report)
        self.assertEqual(report["status"], "ok")
        self.assertIn(report["data"]["format_used"], ("json", "plain"))
        self.assertLessEqual(report["data"]["returned_count"], 5)
        self.assertGreaterEqual(report["data"]["total_matched"], 1)

    def test_real_status_systemd_journald(self):
        code, report = self._run_cli("status", "--unit", "systemd-journald.service", "--scope", "system")
        self.assertEqual(code, 0, report)
        self.assertEqual(report["status"], "ok")
        self.assertEqual(report["data"]["service"]["unit"], "systemd-journald.service")
        self.assertTrue(report["data"]["protected_by_baseline"])
        self.assertNotEqual(report["data"]["service"]["load_state"], "not-found")

    def test_real_plan_blocks_protected_system_service(self):
        code, report = self._run_cli("plan", "restart", "--unit", "systemd-journald.service", "--scope", "system")
        self.assertEqual(code, 5, report)
        self.assertEqual(report["status"], "error")
        self.assertEqual(report["errors"][0]["code"], "E_PROTECTED_UNIT")


if __name__ == "__main__":
    unittest.main()
