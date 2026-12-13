#!/usr/bin/env python3
"""Run log and disk skill checks from an isolated offline installation."""

import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile


ROOT = Path(__file__).resolve().parents[1]
SKILLS = ("linux-log-analysis", "linux-disk-usage")
SKILL_DIR = ROOT / "skills" / "linux-generic"


def run(args, cwd, timeout=75):
    return subprocess.run(args, cwd=cwd, capture_output=True, text=True,
                          timeout=timeout, check=False)


def check(result):
    if result.returncode:
        raise SystemExit(result.stderr or result.stdout or f"Exit code {result.returncode}")


def cli(work, skill, script, *args, code=0):
    path = work / "installed" / skill / "scripts" / script
    result = run([sys.executable, "-B", str(path), *args], work)
    report = json.loads(result.stdout)
    if result.returncode != code:
        raise SystemExit(f"{skill} {args[0]} exit {result.returncode}: {report.get('error')}")
    return report


def require(condition, label):
    if not condition:
        raise SystemExit(f"Smoke check failed: {label}")


def main():
    if sys.platform != "linux":
        raise SystemExit("This smoke check requires Linux.")
    with tempfile.TemporaryDirectory(prefix="ok-log-disk-smoke-") as temporary:
        work = Path(temporary)
        release = Path("/etc/os-release").read_text(encoding="utf-8")
        print(next((line for line in release.splitlines() if line.startswith("PRETTY_NAME=")),
                   "PRETTY_NAME unavailable"))
        print(f"Kernel {platform.release()} ({platform.machine()})")
        print(f"Python {platform.python_version()}")
        journal_version = run(["journalctl", "--version"], work)
        check(journal_version)
        print(journal_version.stdout.splitlines()[0], flush=True)
        for skill in SKILLS:
            tests = run([sys.executable, "-B", "-m", "unittest", "discover",
                         "-s", str(SKILL_DIR / skill / "tests"), "-v"], work)
            print(tests.stderr, end="", flush=True)
            check(tests)
            require("skipped" not in tests.stderr.lower(), f"{skill} Linux tests ran")

        # install.sh preserves source directory modes. A read-only ISO would
        # otherwise leave its staging directory unwritable during cleanup.
        source = work / "source"
        for skill in SKILLS:
            target = source / "skills" / "linux-generic" / skill
            shutil.copytree(SKILL_DIR / skill, target)
            for directory, _, _ in os.walk(target):
                os.chmod(directory, 0o700)
        installer = run(["bash", str(ROOT / "install.sh"), "--offline", str(source),
                         "--agent", "kylin-bot", "--target", str(work / "installed"),
                         "--skill", ",".join(SKILLS), "--strict"], work)
        check(installer)
        # KylinBot 0.7.5 discovers skills directly under the skills root.
        installed = work / "installed"
        for skill in SKILLS:
            entry = installed / "linux-generic" / skill / "SKILL.md"
            require(entry.is_file(), f"installed {skill}")
            (installed / skill).symlink_to(entry.parent.relative_to(installed))

        def log(*args, code=0):
            return cli(work, SKILLS[0], "log_analysis.py", *args, code=code)

        def disk(*args, code=0):
            return cli(work, SKILLS[1], "disk_usage.py", *args, code=code)

        journal = log("journal", "--scope", "login", "--limit", "5")
        require(journal["status"] in {"ok", "empty"} and journal["scanned"] <= 5, "login journal")
        fixture = work / "sample.log"
        fixture.write_text("Dec  2 09:00:00 synthetic kernel: Buffer I/O error on dev sample\n",
                           encoding="utf-8")
        syslog = log("syslog", "--scope", "kernel", "--file", str(fixture))
        require(syslog["events"] == {"storage_io_error": 1}, "syslog event")
        missing = log("syslog", "--file", str(work / "missing.log"), code=1)
        require(missing["error"] == "file_missing", "missing log")

        overview = disk("usage")
        require(any(row["mount"] == "/" for row in overview["volumes"]), "root in overview")
        volume = disk("usage", "--path", "/")["volumes"][0]
        root = os.statvfs("/")
        require(volume["total_bytes"] == root.f_blocks * root.f_frsize, "root capacity")
        folder = work / "scan"
        folder.mkdir()
        (folder / "payload").write_bytes(b"sample" * 8192)
        scan = disk("scan", "--path", str(folder))
        require(scan["status"] == "ok" and scan["entries_scanned"] == 1
                and scan["top_files"][0]["allocated_bytes"] > 0, "directory scan")
        invalid = disk("scan", "--path", str(fixture), code=1)
        require(invalid["error"] == "not_directory", "regular file scan target")

        print(json.dumps({
            "status": "ok", "offline_kylin_bot_layout": True,
            "journal_status": journal["status"], "journal_scanned": journal["scanned"],
            "syslog_events": syslog["events"], "log_error": missing["error"],
            "overview_status": overview["status"], "scan_status": scan["status"],
            "scan_error": invalid["error"],
        }))


if __name__ == "__main__":
    main()
