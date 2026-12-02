#!/usr/bin/env python3
"""Read-only filesystem capacity and directory usage for Linux."""

import argparse
from contextlib import contextmanager
from dataclasses import dataclass
import errno
import heapq
import json
import os
import posixpath
import re
import signal
import stat
import sys
from typing import Iterator


PSEUDO_TYPES = frozenset("""
    autofs binfmt_misc bpf cgroup cgroup2 configfs debugfs devpts devtmpfs
    efivarfs fusectl hugetlbfs mqueue nsfs proc pstore ramfs rpc_pipefs
    securityfs selinuxfs sysfs tracefs
""".split())
REMOTE_TYPES = frozenset("""
    9p afs ceph cifs fuse.ceph fuse.glusterfs fuse.rclone fuse.sshfs
    glusterfs nfs nfs4 smb3 smbfs
""".split())
OVERVIEW_EXCLUDED_TYPES = PSEUDO_TYPES | REMOTE_TYPES
MOUNT_ESCAPE = re.compile(rb"\\(040|011|012|134)")


class DiskError(Exception):
    pass


class Parser(argparse.ArgumentParser):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, allow_abbrev=False, **kwargs)

    def error(self, message):
        raise DiskError("invalid_arguments")


def bounded_int(low, high):
    def parse(value):
        number = int(value)
        if not low <= number <= high:
            raise argparse.ArgumentTypeError(f"expected {low}–{high}")
        return number

    return parse


def absolute_path(value):
    if not value.startswith("/") or "\0" in value:
        raise argparse.ArgumentTypeError("expected an absolute Linux path")
    return value


def arguments(argv):
    parser = Parser(description=__doc__)
    commands = parser.add_subparsers(dest="mode", required=True)
    usage = commands.add_parser("usage", help="query filesystem space and inodes")
    usage.add_argument("--path", type=absolute_path)
    scan = commands.add_parser("scan", help="rank directories and regular files")
    scan.add_argument("--path", type=absolute_path, required=True)
    scan.add_argument("--top", type=bounded_int(1, 100), default=10)
    scan.add_argument("--max-entries", type=bounded_int(1, 1_000_000), default=200_000)
    for command in (usage, scan):
        command.add_argument("--timeout", type=bounded_int(1, 300), default=30,
                             help="seconds before aborting the operation")
    return parser.parse_args(argv)


def parse_mountinfo(lines):
    mounts = {}
    for line in lines:
        left, separator, right = line.rstrip(b"\n").partition(b" - ")
        fields, filesystem = left.split(), right.split()
        if not separator or len(fields) < 6 or len(filesystem) < 3:
            raise DiskError("invalid_mount_table")
        try:
            mount_id = int(fields[0])
        except ValueError as exc:
            raise DiskError("invalid_mount_table") from exc
        target = MOUNT_ESCAPE.sub(lambda match: bytes([int(match[1], 8)]), fields[4])
        mounts[mount_id] = (os.fsdecode(target), os.fsdecode(filesystem[0]))
    if not mounts:
        raise DiskError("invalid_mount_table")
    return mounts


@contextmanager
def opened(path, flags, *, dir_fd=None):
    fd = os.open(path, flags, dir_fd=dir_fd)
    try:
        yield fd
    finally:
        os.close(fd)


def mount_id(fd):
    with open(f"/proc/self/fdinfo/{fd}", "rb") as info:
        for line in info:
            if line.startswith(b"mnt_id:"):
                return int(line.split()[1])
    raise DiskError("mount_id_unavailable")


def usage_counts(total, free, available):
    used = total - free
    capacity = used + available
    percent = (100 * used + capacity - 1) // capacity if capacity > 0 else None
    return used, percent


def volume_row(mount, values):
    target, filesystem = mount
    unit = values.f_frsize or values.f_bsize
    used, percent = usage_counts(values.f_blocks, values.f_bfree, values.f_bavail)
    inodes_used, inodes_percent = usage_counts(values.f_files, values.f_ffree, values.f_favail)
    return {
        "mount": target, "filesystem": filesystem,
        "total_bytes": values.f_blocks * unit, "used_bytes": used * unit,
        "available_bytes": values.f_bavail * unit, "used_percent": percent,
        "inodes_total": values.f_files or None,
        "inodes_used": inodes_used if values.f_files else None,
        "inodes_available": values.f_favail if values.f_files else None,
        "inodes_used_percent": inodes_percent if values.f_files else None,
    }


def os_error(exc):
    return {
        errno.ENOENT: "path_missing",
        errno.ENOTDIR: "not_directory",
        errno.EACCES: "permission_denied",
        errno.EPERM: "permission_denied",
        errno.ELOOP: "symlink_loop",
        errno.ESTALE: "entry_changed",
    }.get(exc.errno, "io_error")


def read_usage(path, mounts):
    if path is not None:
        with opened(path, os.O_PATH | os.O_CLOEXEC) as fd:
            mount = mounts.get(mount_id(fd))
            if mount is None:
                raise DiskError("mount_table_changed")
            return {"path": path, "volumes": [volume_row(mount, os.fstatvfs(fd))], "issues": []}

    volumes, issues = [], []
    for target in sorted({mount[0] for mount in mounts.values()
                          if mount[1] not in OVERVIEW_EXCLUDED_TYPES}):
        try:
            with opened(target, os.O_PATH | os.O_CLOEXEC) as fd:
                mount = mounts.get(mount_id(fd))
                if mount is None or mount[0] != target:
                    issues.append({"mount": target, "error": "mount_table_changed"})
                elif mount[1] not in OVERVIEW_EXCLUDED_TYPES:
                    volumes.append(volume_row(mount, os.fstatvfs(fd)))
        except OSError as exc:
            issues.append({"mount": target, "error": os_error(exc)})
    return {"path": None, "volumes": volumes, "issues": issues}


def rank(heap, size, path, limit):
    heapq.heappush(heap, (size, path))
    if len(heap) > limit:
        heapq.heappop(heap)


def ranked_rows(heap):
    return [{"path": path, "allocated_bytes": size} for size, path in sorted(heap, reverse=True)]


@dataclass
class Directory:
    path: str
    fd: int
    entries: Iterator[os.DirEntry]
    allocated: int

    def close(self):
        try:
            self.entries.close()
        finally:
            os.close(self.fd)


def open_directory(path, flags, *, parent_fd=None, expected=None):
    name = path if parent_fd is None else posixpath.basename(path)
    fd = os.open(name, flags, dir_fd=parent_fd)
    try:
        info = os.fstat(fd)
        if expected is not None and (info.st_dev, info.st_ino) != expected:
            raise OSError(errno.ESTALE, "directory changed")
        if parent_fd is None:
            path = os.readlink(f"/proc/self/fd/{fd}")
        return Directory(path, fd, os.scandir(fd), info.st_blocks * 512), info.st_dev
    except BaseException:
        os.close(fd)
        raise


def scan_directory(path, mounts, top, max_entries):
    mountpoints = {mount[0] for mount in mounts.values()}
    directory_flags = os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC
    directories, files, hardlinks = [], [], set()
    scanned = skipped_mounts = skipped_symlinks = skipped_hardlinks = 0
    walk_errors = {}
    truncated = False

    root, root_device = open_directory(path, directory_flags)
    stack = [root]
    try:
        while stack:
            current = stack[-1]
            try:
                entry = None if truncated else next(current.entries, None)
            except OSError as exc:
                code = os_error(exc)
                walk_errors[code] = walk_errors.get(code, 0) + 1
                entry = None
            if entry is not None and scanned == max_entries:
                truncated = True
                entry = None
            if entry is None:
                stack.pop().close()
                if stack:
                    stack[-1].allocated += current.allocated
                if len(stack) == 1:
                    rank(directories, current.allocated, current.path, top)
                continue
            scanned += 1
            child = posixpath.join(current.path, entry.name)
            if child in mountpoints:
                skipped_mounts += 1
                continue
            try:
                info = entry.stat(follow_symlinks=False)
                if info.st_dev != root_device:
                    skipped_mounts += 1
                    continue
                if stat.S_ISLNK(info.st_mode):
                    skipped_symlinks += 1
                    continue
                if stat.S_ISDIR(info.st_mode):
                    directory, _ = open_directory(
                        child, directory_flags | os.O_NOFOLLOW,
                        parent_fd=current.fd, expected=(info.st_dev, info.st_ino),
                    )
                    stack.append(directory)
                    continue
                if not stat.S_ISREG(info.st_mode):
                    continue
                if info.st_nlink > 1:
                    identity = (info.st_dev, info.st_ino)
                    if identity in hardlinks:
                        skipped_hardlinks += 1
                        continue
                    hardlinks.add(identity)
                allocated = info.st_blocks * 512
                current.allocated += allocated
                rank(files, allocated, child, top)
            except OSError as exc:
                code = os_error(exc)
                walk_errors[code] = walk_errors.get(code, 0) + 1
    finally:
        for directory in reversed(stack):
            directory.close()

    return {
        "path": root.path,
        "top": top,
        "max_entries": max_entries,
        "entries_scanned": scanned,
        "entry_limit_reached": truncated,
        "allocated_bytes": root.allocated,
        "skipped_mounts": skipped_mounts,
        "skipped_symlinks": skipped_symlinks,
        "skipped_hardlinks": skipped_hardlinks,
        "walk_errors": walk_errors,
        "top_directories": ranked_rows(directories),
        "top_files": ranked_rows(files),
    }


def timeout_handler(_signal, _frame):
    raise DiskError("timeout")


def collect(args):
    if sys.platform != "linux":
        raise DiskError("unsupported_platform")
    previous_handler = signal.signal(signal.SIGALRM, timeout_handler)
    signal.alarm(args.timeout)
    try:
        try:
            with open("/proc/self/mountinfo", "rb") as source:
                mounts = parse_mountinfo(source)
        except OSError as exc:
            raise DiskError("mount_table_unavailable") from exc
        if args.mode == "usage":
            result = read_usage(args.path, mounts)
            status = "partial" if result["issues"] else "ok" if result["volumes"] else "empty"
        else:
            result = scan_directory(args.path, mounts, args.top, args.max_entries)
            status = "partial" if result["walk_errors"] or result["entry_limit_reached"] else "ok"
        return {"status": status, "mode": args.mode, **result}
    finally:
        signal.alarm(0)
        signal.signal(signal.SIGALRM, previous_handler)


def main(argv=None):
    try:
        result = collect(arguments(argv))
    except DiskError as exc:
        print(json.dumps({"status": "error", "error": str(exc)}))
        return 2 if str(exc) == "invalid_arguments" else 1
    except OSError as exc:
        print(json.dumps({"status": "error", "error": os_error(exc)}))
        return 1
    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
