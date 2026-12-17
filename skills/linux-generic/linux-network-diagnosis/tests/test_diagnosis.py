"""用合成命令输出复现常见网络问题，另在 Linux 验证真实子进程的限制。"""

import json
from pathlib import Path
import sys
import time
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import collector
import main as network


class DiagnosisTests(unittest.TestCase):
    def setUp(self):
        self.commands = []
        self.outputs = {
            "link": [{"ifname": "eth0", "flags": ["UP", "LOWER_UP"], "operstate": "UP"}],
            "address": [{"ifname": "eth0", "addr_info": [{"local": "192.0.2.5", "scope": "global"}]}],
            "-4": [{"dst": "default", "dev": "eth0", "gateway": "192.0.2.1"}],
            "-6": [],
            "resolvectl": (0, "Link 2 (eth0): 192.0.2.53", ""),
            "getent": (0, "192.0.2.8 STREAM server.example", ""),
            "ping": (0, "1 packets transmitted, 1 received", ""),
        }

    def run_fixture(self, *, target=None, interface=None):
        def runner(candidate, deadline):
            argv = candidate.get("argv", [candidate.get("path")])
            self.commands.append(argv)
            key = argv[2] if argv[0] == "ip" else argv[0]
            result = self.outputs[key]
            if isinstance(result, Exception):
                raise result
            if isinstance(result, list):
                return 0, json.dumps(result), ""
            return result

        request = network.Request("diagnose", interface=interface, target=target, active=target is not None)
        report = collector.execute(network.build_plan(network.validate_request(request)), runner)
        self.checks = {check["id"]: check for check in report["checks"]}
        return report["diagnosis"]

    def test_missing_ping_preserves_resolution(self):
        self.outputs["ping"] = FileNotFoundError()
        diagnosis = self.run_fixture(target="server.example")
        self.assertEqual(self.checks["name_resolution"]["status"], "ok")
        self.assertEqual(self.checks["icmp"]["status"], "unknown")
        self.assertEqual(self.checks["icmp"]["evidence"][-1]["error"], "unavailable")
        self.assertEqual(diagnosis["status"], "unknown")

    def test_ipv4_target_replies(self):
        diagnosis = self.run_fixture(target="192.0.2.8")
        self.assertEqual(diagnosis["status"], "observed")
        self.assertEqual(self.checks["name_resolution"]["status"], "skipped")
        self.assertEqual(self.checks["icmp"]["evidence"][0]["data"], {"reply": True})

    def test_ipv6_only_route_and_address(self):
        self.outputs["-4"] = []
        self.outputs["-6"] = [{"dst": "default", "dev": "eth0"}]
        self.outputs["address"][0]["addr_info"][0]["local"] = "2001:db8::a"
        self.assertEqual(self.run_fixture()["findings"], [])

    def test_disconnected_interface(self):
        self.outputs["link"][0].update(operstate="DOWN", flags=["UP", "NO-CARRIER"])
        self.assertEqual(self.run_fixture(interface="eth0")["status"], "attention")
        self.assertEqual(self.checks["link"]["status"], "warning")

    def test_link_local_address_only(self):
        self.outputs["address"][0]["addr_info"] = [{"local": "fe80::1", "scope": "link"}]
        self.run_fixture()
        self.assertEqual(self.checks["addresses"]["status"], "warning")

    def test_only_local_route(self):
        self.outputs["-4"] = [{"dst": "192.0.2.0/24", "dev": "eth0"}]
        findings = self.run_fixture()["findings"]
        self.assertEqual(findings[0]["checks"], ["routes_ipv4", "routes_ipv6"])

    def test_ip_replies_but_name_fails(self):
        self.run_fixture(target="192.0.2.8")
        self.assertEqual(self.checks["icmp"]["status"], "ok")
        self.outputs["getent"] = (2, "", "")
        self.run_fixture(target="server.example")
        self.assertEqual(self.checks["name_resolution"]["status"], "warning")
        self.assertEqual(self.checks["icmp"]["status"], "skipped")

    def test_no_echo_is_limited_to_target_probe(self):
        self.outputs["ping"] = (1, "1 transmitted, 0 received", "")
        findings = self.run_fixture(target="server.example")["findings"]
        self.assertEqual([f["checks"] for f in findings], [["icmp"]])
        self.assertEqual(self.checks["name_resolution"]["status"], "ok")

    def test_passive_checks_do_not_resolve_or_ping(self):
        self.run_fixture()
        self.assertEqual({argv[0] for argv in self.commands}, {"ip", "resolvectl"})

    def test_dns_backends_fall_back_with_scope(self):
        self.outputs["resolvectl"] = FileNotFoundError()
        self.outputs["nmcli"] = (0, "GENERAL.DEVICE:eth0\nIP6.DNS[1]:2001\\:db8\\:\\:53", "")
        self.run_fixture(interface="eth0")
        events = self.checks["dns_configuration"]["evidence"]
        self.assertEqual(events[0]["error"], "unavailable")
        self.assertEqual(events[1]["data"], [{"address": "2001:db8::53", "scope": "eth0"}])
        self.outputs["nmcli"] = FileNotFoundError()
        self.outputs["/etc/resolv.conf"] = (0, "nameserver 127.0.0.53", "")
        self.run_fixture(interface="eth0")
        self.assertEqual(self.checks["dns_configuration"]["evidence"][-1]["data"][0]["scope"], "system")

    def test_partial_failures_keep_other_evidence(self):
        self.outputs["link"] = (1, "", "Operation not permitted")
        self.outputs["-6"] = collector.ProbeError("timeout")
        self.outputs["address"] = (0, "bad JSON", "")
        self.assertEqual(self.run_fixture()["status"], "unknown")
        for key, kind in [("link", "permission_denied"), ("routes_ipv6", "timeout"), ("addresses", "invalid_output")]:
            self.assertEqual(self.checks[key]["evidence"][0]["error"], kind)
        self.assertEqual(self.checks["routes_ipv4"]["status"], "ok")


@unittest.skipUnless(sys.platform.startswith("linux"), "真实子进程采集使用 Linux 管道")
class RunnerTests(unittest.TestCase):
    def test_timeout_terminates_child(self):
        candidate = {"kind": "command", "argv": [sys.executable, "-c", "import time; time.sleep(10)"]}
        with self.assertRaises(collector.ProbeError) as caught:
            collector.run(candidate, time.monotonic() + 0.2)
        self.assertEqual(caught.exception.kind, "timeout")

    def test_large_output_is_rejected(self):
        candidate = {"kind": "command", "argv": [sys.executable, "-c", "print('x' * 300000)"]}
        with self.assertRaises(collector.ProbeError) as caught:
            collector.run(candidate, time.monotonic() + 3)
        self.assertEqual(caught.exception.kind, "output_limit")
