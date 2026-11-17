#!/usr/bin/env python3
"""Manage the huanghe-proposed stanza in /etc/apt/sources.list.d/openkylin.sources.

This source is NOT part of the factory openKylin config (the factory file ships
with huanghe / huanghe-security / huanghe-update only). This tool adds or
removes just the huanghe-proposed stanza and never touches the others.

Usage:
  manage_huanghe_proposed.py status              # show whether stanza exists
  manage_huanghe_proposed.py add [--update]      # add stanza (+ optional apt update)
  manage_huanghe_proposed.py remove              # remove stanza
  any action accepts --file PATH  (e.g. a /tmp copy, for testing / dry-run)

Elevation:
  add/remove auto re-execute via `pkexec`, which pops the desktop polkit
  authentication dialog (kare / ukui polkit agent). No manual sudo needed.
  If no graphical session is available (e.g. headless SSH), pkexec fails and
  the script prints the equivalent sudo command to run manually.

Safety:
  * real backups go to /var/backups/, never into /etc/apt/sources.list.d/
  * idempotent: add-on-existing / remove-on-missing are no-ops
  * edits are byte-preserving for all content outside the huanghe-proposed stanza
  * atomic write preserves the original file's permission bits
"""
import argparse
import datetime
import os
import re
import shutil
import subprocess
import sys
import tempfile

DEFAULT_FILE = "/etc/apt/sources.list.d/openkylin.sources"
TARGET_SUITE = "huanghe-proposed"
BACKUP_DIR = "/var/backups"   # real backups never land in /etc/apt/sources.list.d/

STANZA = "\n".join([
    "# huanghe-proposed source (not factory default)",
    "Types: deb",
    "URIs: http://archive.build.openkylin.top/openkylin/",
    "Suites: huanghe-proposed",
    "Components: main cross pty",
    "Signed-By: /usr/share/keyrings/openkylin-archive-keyring.gpg",
])

SUITES_RE = re.compile(r"^\s*Suites\s*:\s*(\S+)")


def stanza_suites(lines):
    """Return the Suites value of a stanza (list of lines), or None."""
    for line in lines:
        m = SUITES_RE.match(line)
        if m:
            return m.group(1)
    return None


def stanza_ranges(text):
    """Return [(start_line_idx, end_line_idx)] of contiguous non-blank runs."""
    lines = text.splitlines(keepends=True)
    ranges, i = [], 0
    while i < len(lines):
        if lines[i].strip():
            start = i
            while i < len(lines) and lines[i].strip():
                i += 1
            ranges.append((start, i))
        else:
            i += 1
    return lines, ranges


def find_target(text):
    """Return (lines, range, ordinal) of the huanghe-proposed stanza, or (lines, None, None)."""
    lines, ranges = stanza_ranges(text)
    for i, (start, end) in enumerate(ranges):
        if stanza_suites(lines[start:end]) == TARGET_SUITE:
            return lines, (start, end), i + 1
    return lines, None, None


def is_apt_target(path):
    return os.path.realpath(path).startswith(os.path.realpath("/etc/apt") + os.sep)


def ensure_root(path):
    if is_apt_target(path) and os.geteuid() != 0:
        elevate_via_pkexec()


def elevate_via_pkexec():
    """Re-exec self via pkexec so the desktop polkit auth dialog pops up.

    On success the child runs as root and proceeds; if the user cancels or no
    graphical session exists, print the manual sudo fallback and exit.
    """
    cmd = ["pkexec", sys.executable, os.path.abspath(__file__)] + sys.argv[1:]
    try:
        rc = subprocess.call(cmd)
    except FileNotFoundError:
        rc = 127
    if rc != 0:
        print("\nelevated run exited with status %d (cancel, auth failure, or a real" % rc)
        print("error in the elevated command; see output above). To inspect manually:")
        print(f"  sudo {sys.executable} {os.path.abspath(__file__)} {' '.join(sys.argv[1:])}")
    sys.exit(rc)


def backup(path):
    ts = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    if is_apt_target(path):
        # real system file: keep backups out of /etc/apt/sources.list.d/
        os.makedirs(BACKUP_DIR, exist_ok=True)
        bak = os.path.join(BACKUP_DIR, os.path.basename(path) + f".bak-{ts}")
    else:
        # test/dry-run with --file on a copy: keep the backup next to it
        bak = f"{path}.bak-{ts}"
    shutil.copy2(path, bak)
    print(f"backup written: {bak}")
    return bak


def write_atomic(path, content):
    d = os.path.dirname(os.path.abspath(path))
    fd, tmp = tempfile.mkstemp(dir=d, prefix=".sources.tmp-")
    try:
        with os.fdopen(fd, "w") as f:
            f.write(content)
        # preserve the original file's permission bits (mkstemp defaults to 0600)
        try:
            os.chmod(tmp, os.stat(path).st_mode & 0o7777)
        except OSError:
            pass
        os.replace(tmp, path)
    except Exception:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise


def run_apt_update():
    print("running: apt-get update")
    sys.stdout.flush()
    rc = subprocess.call(["apt-get", "update"])
    if rc != 0:
        print(f"warning: apt-get update exited with status {rc} (see output above); "
              f"the source stanza was still added, retry later with: sudo apt-get update")
    return rc


def main():
    ap = argparse.ArgumentParser(description="Add/remove the huanghe-proposed apt source stanza")
    ap.add_argument("action", choices=["status", "add", "remove"])
    ap.add_argument("--file", default=DEFAULT_FILE, help=f"target file (default: {DEFAULT_FILE})")
    ap.add_argument("--update", action="store_true", help="run apt-get update after add")
    args = ap.parse_args()

    path = args.file
    if not os.path.exists(path):
        sys.exit(f"error: {path} does not exist")

    with open(path, "r", encoding="utf-8", errors="replace") as f:
        text = f.read()

    lines, target, ordinal = find_target(text)

    if args.action == "status":
        if target is None:
            print(f"{TARGET_SUITE}: NOT present in {path}")
            return 0
        start, end = target
        print(f"{TARGET_SUITE}: present in {path} (stanza #{ordinal})")
        print("".join(lines[start:end]).rstrip("\n"))
        return 0

    if args.action == "add":
        if target is not None:
            print(f"{TARGET_SUITE}: already present, nothing to do")
            return 0
        ensure_root(path)
        print("⚠️  huanghe-proposed 是开发分支仓库，包含未经充分测试的最新版本包，")
        print("    存在不稳定/兼容性风险，升级前请记得备份重要数据；")
        print("    如遇问题可执行 remove 移除该源。")
        backup(path)
        new_text = text.rstrip("\n") + "\n\n" + STANZA + "\n"
        write_atomic(path, new_text)
        print(f"added {TARGET_SUITE} stanza to {path}")
        if args.update:
            run_apt_update()
        return 0

    if args.action == "remove":
        if target is None:
            print(f"{TARGET_SUITE}: not present, nothing to do")
            return 0
        ensure_root(path)
        backup(path)
        start, end = target
        # drop the stanza plus one adjacent blank line (prefer the one after)
        if end < len(lines) and not lines[end].strip():
            del lines[start:end + 1]
        elif start > 0 and not lines[start - 1].strip():
            del lines[start - 1:end]
        else:
            del lines[start:end]
        write_atomic(path, "".join(lines))
        print(f"removed {TARGET_SUITE} stanza from {path}")
        return 0


if __name__ == "__main__":
    main()
