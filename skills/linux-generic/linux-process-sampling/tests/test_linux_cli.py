import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"


@unittest.skipUnless(sys.platform == "linux", "Linux procfs required")
class LinuxCliTests(unittest.TestCase):
    def setUp(self):
        cwd = tempfile.TemporaryDirectory()
        self.addCleanup(cwd.cleanup)
        self.cwd = cwd.name
        self.target = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"])
        self.addCleanup(self.stop_target)
        self.pid = str(self.target.pid)

    def stop_target(self):
        self.target.terminate()
        self.target.wait(timeout=5)

    def invoke(self, script, *args, expected=0):
        result = subprocess.run(
            [sys.executable, "-B", str(SCRIPTS / script), *args],
            cwd=self.cwd, capture_output=True, text=True, timeout=8,
        )
        self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
        self.assertEqual(result.stderr, "")
        return [json.loads(line) for line in result.stdout.splitlines()]

    def test_group_reads_real_pss(self):
        result, = self.invoke("observe.py", "group", self.pid)
        self.assertEqual(result["root"], self.target.pid)
        self.assertEqual(result["initial_count"], 1)
        self.assertTrue(result["same_tree_at_end"])
        self.assertEqual(result["pss_readable"], 1)
        self.assertGreater(result["pss_measured_kib"], 0)

    def test_capture_and_wait_sample_real_procfs(self):
        ready, first, last = self.invoke(
            "observe.py", "capture", "--pid", self.pid, "--seconds", "0.2", "--interval", "0.1"
        )
        self.assertEqual(ready["event"], "ready")
        self.assertEqual(last["scope_root"]["pid"], self.target.pid)
        self.assertGreater(last["t"], first["t"])
        threads, = self.invoke("observe.py", "wait", self.pid, "--samples", "2", "--interval", "0.1")
        self.assertEqual(sum(t["observations"] for t in threads if t["tid"] == self.target.pid), 2)

    def test_limits_reads_real_cgroup(self):
        cgroup = (Path("/proc") / self.pid / "cgroup").read_text().splitlines()
        mountinfo = Path("/proc/self/mountinfo").read_text()
        if not any(line.startswith("0::") for line in cgroup) or " - cgroup2 " not in mountinfo:
            self.skipTest("cgroup v2 is not mounted for this process")
        result, = self.invoke("limits.py", self.pid, "--seconds", "0.1")
        self.assertEqual(result["pid"], self.target.pid)
        self.assertTrue(result["levels"])
        self.assertTrue(any("usage_usec" in level["cpu.stat.delta"] for level in result["levels"].values()))

    def test_missing_pid_returns_json(self):
        for script, args in (("observe.py", ["group"]), ("limits.py", [])):
            with self.subTest(script=script):
                error, = self.invoke(script, *args, "1073741824", expected=1)
                self.assertEqual(error["error"]["code"], "target_unavailable")
