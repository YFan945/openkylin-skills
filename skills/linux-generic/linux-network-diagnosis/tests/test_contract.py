"""CLI 契约测试。"""

import contextlib
import importlib.util
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import unittest
from unittest import mock


ENTRY = Path(__file__).resolve().parents[1] / "scripts" / "main.py"
SPEC = importlib.util.spec_from_file_location("network_diagnosis", ENTRY)
network = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = network
SPEC.loader.exec_module(network)


class ContractTests(unittest.TestCase):
    def call_cli(self, *args):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            code = network.main(list(args))
        return code, json.loads(output.getvalue())

    def assert_rejected(self, *args):
        code, report = self.call_cli(*args)
        self.assertEqual(code, 2)
        self.assertEqual(report["status"], "error")
        self.assertEqual(report["errors"][0]["code"], "E_INVALID_ARGUMENT")
        self.assertEqual(report["checks"], [])
        self.assertEqual(report["diagnosis"]["status"], "not_run")

    def test_default_plan_contains_no_observations(self):
        code, report = self.call_cli()
        self.assertEqual(code, 0)
        self.assertEqual(report["status"], "planned")
        self.assertEqual(report["execution_supported"], sys.platform.startswith("linux"))
        self.assertEqual(report["diagnosis"], {"status": "not_run", "findings": []})
        self.assertTrue(all(item["evidence"] == [] for item in report["checks"]))
        probes = [item for item in report["checks"] if item["active"]]
        self.assertTrue(all(item["status"] == "skipped" and not item["candidates"] for item in probes))

    def test_hostname_active_plan_does_not_collect(self):
        with mock.patch.object(network, "collect", side_effect=AssertionError("不应执行采集")) as collector:
            code, report = self.call_cli("plan", "--active", "--target", "example.com")
        self.assertEqual(code, 0)
        collector.assert_not_called()
        self.assertEqual(report["request"]["target"], "example.com")
        probes = [item for item in report["checks"] if item["active"]]
        self.assertEqual(len(probes), 2)
        for item in probes:
            self.assertEqual(item["status"], "planned")
            self.assertIn("example.com", item["candidates"][0]["argv"])

    def test_ip_target_skips_name_resolution(self):
        code, report = self.call_cli("plan", "--active", "--target", "192.0.2.1")
        self.assertEqual(code, 0)
        resolver = next(item for item in report["checks"] if item["id"] == "name_resolution")
        self.assertEqual(resolver["status"], "skipped")
        self.assertEqual(resolver["candidates"], [])

    def test_ipv6_active_plan(self):
        code, report = self.call_cli("plan", "--active", "--target", "2001:db8::1")
        self.assertEqual(code, 0)
        probe = next(item for item in report["checks"] if item["id"] == "icmp")
        self.assertIn("2001:db8::1", probe["candidates"][0]["argv"])
        self.assertIn("-6", probe["candidates"][0]["argv"])

    def test_specified_interface_and_timeout(self):
        code, report = self.call_cli("plan", "--interface", "eth0", "--timeout", "3")
        self.assertEqual(code, 0)
        interface_checks = [item for item in report["checks"] if item["id"] in ("link", "addresses", "routes_ipv4", "routes_ipv6")]
        for item in interface_checks:
            self.assertIn("eth0", item["candidates"][0]["argv"])
        self.assertTrue(all(item["timeout_seconds"] == 3 for item in report["checks"]))

    def test_target_does_not_implicitly_enable_probes(self):
        code, report = self.call_cli("plan", "--target", "example.com")
        self.assertEqual(code, 0)
        self.assertTrue(all(item["status"] == "skipped" for item in report["checks"] if item["active"]))

    def test_active_requires_explicit_target(self):
        self.assert_rejected("plan", "--active")

    def test_target_cannot_contain_a_command(self):
        self.assert_rejected("plan", "--active", "--target", "example.com;id")

    def test_non_linux_diagnose_returns_structured_error(self):
        with mock.patch.object(network.sys, "platform", "win32"):
            code, report = self.call_cli("diagnose")
        self.assertEqual(code, 3)
        self.assertEqual(report["status"], "error")
        self.assertEqual(report["errors"][0]["code"], "E_UNSUPPORTED_PLATFORM")
        self.assertEqual(report["diagnosis"]["status"], "not_run")
        self.assertEqual(report["checks"], [])

    def test_real_cli_stdout_is_single_json_document(self):
        result = subprocess.run(
            [sys.executable, str(ENTRY), "plan"], capture_output=True, text=True,
            encoding="utf-8", env={**os.environ, "PYTHONUTF8": "1"}, timeout=10,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["status"], "planned")


if __name__ == "__main__":
    unittest.main()
