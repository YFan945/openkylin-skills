import errno
from contextlib import nullcontext
import importlib.util
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "disk_usage.py"
SPEC = importlib.util.spec_from_file_location("disk_usage", SCRIPT)
disk = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(disk)


def mount_line(mount_id, target, filesystem=b"ext4"):
    return b"%d 1 8:1 / %s rw shared:7 - %s /dev/sda1 rw\n" % (
        mount_id, target, filesystem,
    )


def run_cli(*args):
    result = subprocess.run([sys.executable, str(SCRIPT), *args],
                            capture_output=True, text=True, timeout=15)
    return result.returncode, json.loads(result.stdout)


def statvfs_fixture(**overrides):
    values = dict(f_frsize=1024, f_bsize=4096, f_blocks=100, f_bfree=30,
                  f_bavail=20, f_files=100, f_ffree=61, f_favail=60)
    values.update(overrides)
    return SimpleNamespace(**values)


class InterfaceTests(unittest.TestCase):
    def test_usage_defaults(self):
        args = disk.arguments(["usage"])
        self.assertIsNone(args.path)
        self.assertEqual(args.timeout, 30)

    def test_scan_accepts_literal_path(self):
        args = disk.arguments(["scan", "--path", "/data/中 文\n.log"])
        self.assertEqual(args.path, "/data/中 文\n.log")
        self.assertEqual((args.top, args.max_entries), (10, 200_000))

    def test_scan_requires_path(self):
        self.assertEqual(run_cli("scan"), (2, {"status": "error", "error": "invalid_arguments"}))

    def test_relative_path_rejected(self):
        self.assertEqual(run_cli("usage", "--path", "../data")[1]["error"], "invalid_arguments")

    def test_numeric_ranges(self):
        for option, value in (("--top", "0"), ("--max-entries", "1000001"), ("--timeout", "301")):
            with self.subTest(option=option), self.assertRaisesRegex(disk.DiskError, "invalid_arguments"):
                disk.arguments(["scan", "--path", "/", option, value])

    def test_mount_table_with_optional_fields_and_escapes(self):
        mounts = disk.parse_mountinfo([
            mount_line(29, b"/"), mount_line(32, rb"/mnt/a\040b\011c\012d\134e", b"tmpfs"),
        ])
        self.assertEqual(mounts, {29: ("/", "ext4"), 32: ("/mnt/a b\tc\nd\\e", "tmpfs")})

    def test_invalid_mount_table(self):
        for lines in ([], [b"bad\n"], [mount_line(1, b"/").replace(b"1 ", b"x ", 1)]):
            with self.subTest(lines=lines), self.assertRaisesRegex(disk.DiskError, "invalid_mount_table"):
                disk.parse_mountinfo(lines)

    def test_capacity_excludes_reserved_blocks_from_available(self):
        row = disk.volume_row(("/", "ext4"), statvfs_fixture())
        self.assertEqual((row["total_bytes"], row["used_bytes"], row["available_bytes"]),
                         (102400, 71680, 20480))
        self.assertEqual((row["used_percent"], row["inodes_used_percent"]), (78, 40))

    def test_undefined_inode_statistics(self):
        values = statvfs_fixture(f_frsize=0, f_blocks=0, f_bfree=0, f_bavail=0,
                                 f_files=0, f_ffree=0, f_favail=0)
        row = disk.volume_row(("/test", "customfs"), values)
        self.assertIsNone(row["used_percent"])
        self.assertTrue(all(value is None for key, value in row.items() if key.startswith("inodes")))

    def test_usage_path_uses_actual_mount_id_including_remote(self):
        mounts = {1: ("/", "ext4"), 2: ("/remote", "nfs4")}
        with patch.object(os, "O_PATH", 0, create=True), \
             patch.object(os, "O_CLOEXEC", 0, create=True), \
             patch.object(os, "fstatvfs", return_value=statvfs_fixture(), create=True), \
             patch.object(disk, "opened", return_value=nullcontext(7)), \
             patch.object(disk, "mount_id", return_value=2):
            row = disk.read_usage("/link/to/nfs", mounts)["volumes"][0]
        self.assertEqual((row["mount"], row["filesystem"]), ("/remote", "nfs4"))

    def test_overview_uses_visible_mount_and_surfaces_unreadable_mounts(self):
        mounts = {1: ("/", "ext4"), 2: ("/remote", "nfs"), 3: ("/proc", "proc"),
                  4: ("/data", "ext4"), 5: ("/data", "tmpfs"), 6: ("/denied", "ext4")}

        def open_mount(target, flags):
            if target == "/denied":
                raise PermissionError(errno.EACCES, "denied")
            return nullcontext({"/": 1, "/data": 5}[target])

        with patch.object(os, "O_PATH", 0, create=True), \
             patch.object(os, "O_CLOEXEC", 0, create=True), \
             patch.object(os, "fstatvfs", return_value=statvfs_fixture(), create=True), \
             patch.object(disk, "opened", side_effect=open_mount), \
             patch.object(disk, "mount_id", side_effect=lambda fd: fd):
            report = disk.read_usage(None, mounts)
        self.assertEqual([(row["mount"], row["filesystem"]) for row in report["volumes"]],
                         [("/", "ext4"), ("/data", "tmpfs")])
        self.assertEqual(report["issues"], [{"mount": "/denied", "error": "permission_denied"}])


class Entries:
    def __init__(self, *entries):
        self.iterator = iter(entries)
        self.closed = False

    def __next__(self):
        return next(self.iterator)

    def close(self):
        self.closed = True


class Entry:
    def __init__(self, name, mode=stat.S_IFREG, *, inode=1, blocks=1, links=1, dev=1):
        self.name = name
        self.info = SimpleNamespace(st_mode=mode, st_dev=dev, st_ino=inode,
                                    st_blocks=blocks, st_nlink=links)

    def stat(self, *, follow_symlinks):
        if follow_symlinks:
            raise AssertionError("scan followed a symlink")
        return self.info


class ScanTests(unittest.TestCase):
    def scan(self, tree, top=10, max_entries=99, mounts=None):
        opened = {}

        def open_fixture(path, flags, **kwargs):
            entries = tree[path]
            if isinstance(entries, OSError):
                raise entries
            directory = disk.Directory(path, len(opened) + 10, Entries(*entries), 512)
            opened[path] = directory
            return directory, 1

        with patch.object(os, "O_DIRECTORY", 0, create=True), \
             patch.object(os, "O_NOFOLLOW", 0, create=True), \
             patch.object(os, "O_CLOEXEC", 0, create=True), \
             patch.object(os, "close") as close, \
             patch.object(disk, "open_directory", side_effect=open_fixture):
            report = disk.scan_directory("/scope", mounts or {}, top, max_entries)
            self.assertEqual(close.call_count, len(opened))
        self.assertTrue(all(directory.entries.closed for directory in opened.values()))
        return report

    def test_ranks_nested_files_and_directories_by_blocks(self):
        report = self.scan({
            "/scope": [Entry("file", blocks=2), Entry("a", stat.S_IFDIR), Entry("b", stat.S_IFDIR)],
            "/scope/a": [Entry("nested", stat.S_IFDIR)],
            "/scope/a/nested": [Entry("largest", blocks=8)],
            "/scope/b": [Entry("small", blocks=1)],
        }, top=1)
        self.assertEqual(report["top_directories"], [{"path": "/scope/a", "allocated_bytes": 5120}])
        self.assertEqual(report["top_files"], [{"path": "/scope/a/nested/largest", "allocated_bytes": 4096}])
        self.assertEqual(report["allocated_bytes"], 7680)

    def test_skips_bind_mounts_cross_device_symlinks_and_special_files(self):
        report = self.scan({
            "/scope": [Entry("bind", stat.S_IFDIR), Entry("other-dev", dev=2),
                       Entry("link", stat.S_IFLNK), Entry("pipe", stat.S_IFIFO)],
        }, mounts={42: ("/scope/bind", "ext4")})
        self.assertEqual((report["skipped_mounts"], report["skipped_symlinks"]), (2, 1))
        self.assertEqual(report["top_files"], [])
        self.assertEqual(report["top_directories"], [])

    def test_deduplicates_hardlinks(self):
        report = self.scan({"/scope": [Entry("first", links=2), Entry("alias", links=2)]})
        self.assertEqual(report["skipped_hardlinks"], 1)
        self.assertEqual([row["path"] for row in report["top_files"]], ["/scope/first"])

    def test_partial_budget_preserves_directory_lower_bound(self):
        report = self.scan({
            "/scope": [Entry("dir", stat.S_IFDIR)],
            "/scope/dir": [Entry("included", blocks=3), Entry("omitted", blocks=8)],
        }, max_entries=2)
        self.assertTrue(report["entry_limit_reached"])
        self.assertEqual(report["entries_scanned"], 2)
        self.assertEqual(report["top_directories"][0]["allocated_bytes"], 2048)
        self.assertEqual(report["allocated_bytes"], 2560)

    def test_exact_budget_is_complete(self):
        report = self.scan({"/scope": [Entry("only")]}, max_entries=1)
        self.assertFalse(report["entry_limit_reached"])

    def test_permission_denied_keeps_other_entries(self):
        report = self.scan({
            "/scope": [Entry("denied", stat.S_IFDIR), Entry("visible", blocks=7)],
            "/scope/denied": PermissionError(errno.EACCES, "denied"),
        })
        self.assertEqual(report["walk_errors"], {"permission_denied": 1})
        self.assertEqual(report["top_files"][0]["allocated_bytes"], 3584)


@unittest.skipUnless(sys.platform == "linux", "requires Linux mount and directory descriptors")
class LinuxTests(unittest.TestCase):
    def test_timeout_interrupts_real_blocking_operation(self):
        # Force the storage call to block without relying on disk speed.
        # The production alarm, handler and JSON error path all run unchanged.
        program = """
import sys
import time
from pathlib import Path
sys.path.insert(0, str(Path(sys.argv[1]).parent))
import disk_usage
disk_usage.read_usage = lambda *_: time.sleep(30)
sys.exit(disk_usage.main(["usage", "--timeout", "1"]))
"""
        result = subprocess.run([sys.executable, "-B", "-c", program, str(SCRIPT)],
                                capture_output=True, timeout=8)
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertEqual(json.loads(result.stdout), {"status": "error", "error": "timeout"})

    def test_usage_overview_contains_real_root_filesystem(self):
        code, report = run_cli("usage")
        self.assertEqual(code, 0)
        self.assertIn(report["status"], {"ok", "partial"})
        self.assertIsNone(report["path"])
        roots = [volume for volume in report["volumes"] if volume["mount"] == "/"]
        values = os.statvfs("/")
        self.assertEqual(len(roots), 1)
        self.assertEqual(roots[0]["total_bytes"], values.f_blocks * values.f_frsize)
        self.assertEqual(roots[0]["inodes_total"], values.f_files or None)

    def test_usage_of_real_file_matches_statvfs(self):
        with tempfile.NamedTemporaryFile() as fixture:
            code, report = run_cli("usage", "--path", fixture.name)
            values = os.statvfs(fixture.name)
        self.assertEqual(code, 0)
        self.assertEqual(report["status"], "ok")
        volume = report["volumes"][0]
        self.assertEqual(volume["total_bytes"], values.f_blocks * values.f_frsize)
        self.assertEqual(volume["inodes_total"], values.f_files or None)

    def test_scan_real_tree_with_sparse_file_symlink_and_hardlink(self):
        with tempfile.TemporaryDirectory() as fixture:
            root = Path(fixture)
            folder = root / "sub dir"
            folder.mkdir()
            primary = folder / "日志\n.bin"
            primary.write_bytes(b"a" * 16384)
            (folder / "shortcut").symlink_to(root, target_is_directory=True)
            os.link(primary, folder / "alias")
            sparse = root / "sparse"
            with sparse.open("wb") as stream:
                stream.truncate(16 * 1024 * 1024)
            code, report = run_cli("scan", "--path", fixture)
            self.assertEqual(code, 0)
            self.assertEqual(report["status"], "ok")
            self.assertEqual((report["skipped_hardlinks"], report["skipped_symlinks"]), (1, 1))
            self.assertEqual(report["top_directories"][0]["allocated_bytes"],
                             (folder.stat().st_blocks + primary.stat().st_blocks) * 512)
            sizes = {Path(row["path"]).name: row["allocated_bytes"] for row in report["top_files"]}
            self.assertEqual(len(sizes), 2)
            self.assertEqual(sizes["sparse"], sparse.stat().st_blocks * 512)

    def test_nonexistent_component_before_dot_dot_stays_invalid(self):
        with tempfile.TemporaryDirectory() as fixture:
            code, report = run_cli("scan", "--path", fixture + "/missing/..")
        self.assertEqual((code, report["error"]), (1, "path_missing"))

    def test_scan_rejects_a_regular_file_as_root(self):
        with tempfile.NamedTemporaryFile() as fixture:
            code, report = run_cli("scan", "--path", fixture.name)
        self.assertEqual((code, report["error"]), (1, "not_directory"))


if __name__ == "__main__":
    unittest.main()
