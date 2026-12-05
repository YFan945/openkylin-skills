import contextlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import limits
import observe


def run_cli(main, *args):
    stdout = io.StringIO()
    with contextlib.redirect_stdout(stdout):
        try:
            status = main(list(args))
        except SystemExit as exc:
            status = exc.code
    return status, [json.loads(line) for line in stdout.getvalue().splitlines()]


class FixtureTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(self.enter(tempfile.TemporaryDirectory()))
        self.proc = self.tmp / "proc"
        self.enter(patch.object(observe, "PROC", self.proc))
        self.enter(patch.object(observe.sys, "platform", "linux"))
        self.enter(patch.object(observe.os, "getpid", return_value=999))
        self.enter(patch.object(
            observe.os, "sysconf",
            side_effect={"SC_CLK_TCK": 100, "SC_PAGE_SIZE": 4096}.__getitem__,
            create=True,
        ))
        self.write("self/stat", "")
        self.write_stat("100", state="S")
        self.write_stat("101", parent=100)

    def enter(self, manager):
        value = manager.__enter__()
        self.addCleanup(manager.__exit__, None, None, None)
        return value

    def write(self, name, data):
        path = self.proc / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(data, encoding="utf-8")

    def write_stat(self, name, parent=1, state="R", ticks=0, start=200):
        fields = ["0"] * 22
        fields[0], fields[1] = state, str(parent)
        fields[11], fields[19], fields[21] = str(ticks), str(start), "12"
        pid = Path(name).name
        self.write(f"{name}/stat", f"{pid} (example ) app) " + " ".join(fields) + "\n")

    def set_cgroup(self):
        mount = self.tmp / "cgroup"
        self.leaf = mount / "example"
        self.leaf.mkdir(parents=True)
        path = mount.as_posix().replace(" ", r"\040")
        self.write("self/mountinfo", f"31 1 0:27 / {path} rw - cgroup2 cgroup rw\n")
        self.write("100/cgroup", "0::/example\n")
        (self.leaf / "cpu.max").write_text("25000 100000\n")
        (self.leaf / "cpu.stat").write_text("usage_usec 100\nnr_throttled 2\n")

    def assert_error(self, status, rows, code, exit_code=1):
        self.assertEqual(status, exit_code)
        self.assertEqual(rows[-1]["status"], "error")
        self.assertEqual(rows[-1]["error"]["code"], code)
        self.assertTrue(rows[-1]["error"]["message"])

    def test_group_pss_and_unreadable_member(self):
        self.write("100/smaps_rollup", "Rss: 80 kB\nPss: 60 kB\n")
        self.write_stat("200")
        self.write("200/smaps_rollup", "Pss: 1000 kB\n")
        status, (result,) = run_cli(observe.main, "group", "100")
        self.assertEqual(status, 0)
        self.assertEqual(result["initial_count"], 2)
        self.assertEqual(result["pss_readable"], 1)
        self.assertEqual(result["pss_measured_kib"], 60)
        self.assertTrue(result["same_tree_at_end"])
        self.assertEqual(
            [(m["pid"], m["rss_kib"], m["pss_kib"]) for m in result["members"]],
            [(100, 80, 60), (101, 48, None)],
        )

    def test_group_reports_no_readable_pss_as_null(self):
        status, (result,) = run_cli(observe.main, "group", "100")
        self.assertEqual(status, 0)
        self.assertEqual(result["pss_readable"], 0)
        self.assertIsNone(result["pss_measured_kib"])

    def test_group_missing_target(self):
        self.assert_error(*run_cli(observe.main, "group", "888"), "target_unavailable")

    def test_capture_deltas_and_new_member(self):
        self.write("100/wchan", "do_wait")
        self.write("101/io", "read_bytes: 0\nwrite_bytes: 0\n")

        def activity(_seconds):
            self.write_stat("101", parent=100, ticks=20)
            self.write("101/io", "read_bytes: 0\nwrite_bytes: 4096\n")
            self.write_stat("102", parent=100)

        with patch.object(observe.time, "sleep", side_effect=activity), patch.object(
            observe.time, "monotonic", side_effect=[0, 0, 0.2]
        ):
            status, (ready, sample) = run_cli(
                observe.main, "capture", "--pid", "100", "--seconds", "0.2", "--interval", "0.2"
            )
        self.assertEqual(status, 0)
        self.assertEqual(ready["event"], "ready")
        self.assertEqual(sample["scope_root"]["wchan"], "do_wait")
        self.assertEqual(sample["cpu"][0]["cpu_pct"], 100.0)
        self.assertEqual(sample["writes"][0]["write_bytes"], 4096)
        self.assertEqual([m["pid"] for m in sample["observed_enter"]], [102])

    def test_capture_ends_with_json_error_on_pid_reuse(self):
        with patch.object(observe.time, "sleep", side_effect=lambda _: self.write_stat("100", start=201)):
            status, rows = run_cli(observe.main, "capture", "--pid", "100")
        self.assertEqual(rows[0]["event"], "ready")
        self.assertEqual(len(rows), 2)
        self.assert_error(status, rows, "target_changed")

    def test_wait_counts_channels_and_unreadable_channel(self):
        self.write_stat("100/task/100", state="S")
        self.write_stat("100/task/103", state="S")
        self.write("100/task/100/wchan", "futex_do_wait\n")
        with patch.object(observe.time, "sleep"):
            status, (rows,) = run_cli(observe.main, "wait", "100", "--samples", "2")
        self.assertEqual(status, 0)
        self.assertEqual(
            [(row["tid"], row["wchan"], row["observations"]) for row in rows],
            [(100, "futex_do_wait", 2), (103, "?", 2)],
        )

    def test_wait_reports_unreadable_task_directory(self):
        self.assert_error(*run_cli(observe.main, "wait", "100"), "read_failed")

    def test_limits_checks_leaf_and_ancestor(self):
        self.set_cgroup()
        with patch.object(limits.time, "sleep", side_effect=lambda _: (
            self.leaf / "cpu.stat"
        ).write_text("usage_usec 250100\nnr_throttled 7\n")):
            status, (result,) = run_cli(limits.main, "100", "--seconds", "0.1")
        self.assertEqual(status, 0)
        self.assertEqual(list(result["levels"]), [str(self.leaf), str(self.leaf.parent)])
        self.assertEqual(result["levels"][str(self.leaf)]["cpu.max"], "25000 100000")
        self.assertEqual(
            result["levels"][str(self.leaf)]["cpu.stat.delta"],
            {"usage_usec": 250000, "nr_throttled": 5},
        )

    def test_limits_no_cgroup_v2(self):
        self.write("100/cgroup", "2:cpu:/example\n")
        self.assert_error(*run_cli(limits.main, "100"), "cgroup_unavailable")

    def test_limits_rejects_scope_change(self):
        self.set_cgroup()
        with patch.object(limits.time, "sleep", side_effect=lambda _: self.write("100/cgroup", "0::/\n")):
            self.assert_error(*run_cli(limits.main, "100"), "target_changed")

    def test_invalid_arguments_are_json(self):
        for main, args in (
            (observe.main, ["group", "missing"]),
            (observe.main, ["capture", "--interval", "nan"]),
            (observe.main, ["wait", "100", "--samples", "0"]),
            (limits.main, ["-1"]),
            (limits.main, ["100", "--seconds", "inf"]),
        ):
            with self.subTest(args=args):
                self.assert_error(*run_cli(main, *args), "invalid_arguments", exit_code=2)

    def test_non_linux_errors_without_reading_proc(self):
        with patch.object(observe.sys, "platform", "win32"), patch.object(
            observe.os, "sysconf", side_effect=AssertionError("sysconf should not run")
        ):
            self.assert_error(*run_cli(observe.main, "group", "100"), "unsupported_platform")
            self.assert_error(*run_cli(limits.main, "100"), "unsupported_platform")

    def test_unmounted_procfs(self):
        (self.proc / "self/stat").unlink()
        self.assert_error(*run_cli(observe.main, "group", "100"), "procfs_unavailable")
