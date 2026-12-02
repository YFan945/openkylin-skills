#!/usr/bin/env python3
"""Summarize local Linux logs without returning raw log content."""

import argparse
from collections import Counter, deque
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys


DEFAULT_FILES = {
    "system": "/var/log/syslog",
    "kernel": "/var/log/kern.log",
    "login": "/var/log/auth.log",
}
LOGIN_TAGS = (
    "sshd", "sshd-session", "sshd-auth", "login", "systemd-logind",
    "lightdm", "gdm-password", "sddm", "sddm-helper",
)
PRIORITIES = ("emerg", "alert", "crit", "err", "warning", "notice", "info", "debug")
MAX_FILE_BYTES = 1024 * 1024
EVIDENCE_LIMIT = 20
UNIT_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9@_.:-]{0,246}\.service")
SYSLOG_LINE = re.compile(
    r"^(?:<(?P<pri>[0-9]{1,3})>)?"
    r"(?P<time>[A-Z][a-z]{2} +[0-9]{1,2} [0-9]{2}:[0-9]{2}:[0-9]{2}|"
    r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}"
    r"(?:\.[0-9]{1,9})?(?:Z|[+-][0-9]{2}:[0-9]{2}))"
    r" +\S+ +(?P<tag>[A-Za-z0-9_.@/-]+)(?:\[[0-9]+\])?:\s*(?P<message>.*)$"
)
LOGIN_EVENTS = (
    ("login_failed", re.compile(
        r"^(?:Failed (?:password|publickey|keyboard-interactive) for\b|FAILED LOGIN\b|"
        r"pam_\w+\([^)]*:auth\): authentication failure\b)", re.IGNORECASE
    )),
    ("login_accepted", re.compile(
        r"^Accepted (?:password|publickey|keyboard-interactive)(?:/\S+)? for\b",
        re.IGNORECASE
    )),
    ("session_opened", re.compile(
        r"^(?:New session [^.]+ of user\b|pam_\w+\([^)]*:session\): session opened\b)",
        re.IGNORECASE
    )),
    ("session_closed", re.compile(
        r"^(?:Removed session\b|pam_\w+\([^)]*:session\): session closed\b)",
        re.IGNORECASE
    )),
)
SYSTEM_EVENTS = tuple(
    (name, re.compile(pattern, re.IGNORECASE))
    for name, pattern in (
        ("out_of_memory", r"\bout of memory\b|\boom-kill\b|\boom killer\b"),
        ("storage_io_error", r"\bI/O error\b|\bEXT4-fs error\b|\bBuffer I/O\b"),
        ("disk_full", r"\bno space left on device\b|\bENOSPC\b"),
        ("process_crash", r"\bsegfault\b|\bsegmentation fault\b|\bcore dumped\b"),
        ("service_failure", r"\bfailed to start\b|\bfailed with result\b|\bstart request repeated too quickly\b"),
    )
)


class AnalysisError(Exception):
    def __init__(self, code):
        self.code = code


class JsonParser(argparse.ArgumentParser):
    def error(self, message):
        raise AnalysisError("invalid_arguments")


def make_parser():
    parser = JsonParser(description=__doc__)
    sources = parser.add_subparsers(dest="source", required=True)
    for name in ("journal", "syslog"):
        source = sources.add_parser(name)
        source.add_argument("--scope", choices=tuple(DEFAULT_FILES), default="system")
        source.add_argument("--limit", type=int, default=200, metavar="N", help="1-1000, default 200")
    journal = sources.choices["journal"]
    journal.add_argument("--minutes", type=int, default=60, metavar="N", help="1-10080, default 60")
    journal.add_argument("--unit", metavar="NAME.service")
    journal.add_argument("--priority", choices=PRIORITIES, help="include this severity and higher")
    sources.choices["syslog"].add_argument("--file", type=Path, help="explicit local plain-text log file")
    return parser


def journal_command(args):
    command = [
        "journalctl", "--system", "--no-pager", "--output=json",
        "--output-fields=MESSAGE,PRIORITY,SYSLOG_IDENTIFIER",
        f"--since=-{args.minutes}min", f"--lines={args.limit + 1}",
    ]
    if args.unit:
        command.append(f"--unit={args.unit}")
    if args.priority:
        command.append(f"--priority={args.priority}")
    if args.scope == "kernel":
        command.append("_TRANSPORT=kernel")
    if args.scope == "login":
        command.extend(f"SYSLOG_IDENTIFIER={tag}" for tag in LOGIN_TAGS)
    return command


def read_journal(args):
    env = dict(os.environ, LC_ALL="C", SYSTEMD_COLORS="0")
    try:
        result = subprocess.run(
            journal_command(args), capture_output=True, timeout=15, env=env, check=False
        )
    except FileNotFoundError:
        raise AnalysisError("journalctl_missing") from None
    except PermissionError:
        raise AnalysisError("permission_denied") from None
    except subprocess.TimeoutExpired:
        raise AnalysisError("journal_timeout") from None
    except OSError:
        raise AnalysisError("journal_failed") from None

    diagnostics = result.stderr.lower()
    if any(value in diagnostics for value in (b"insufficient permissions", b"permission denied", b"access denied")):
        raise AnalysisError("permission_denied")
    if b"no journal files were found" in diagnostics:
        raise AnalysisError("journal_unavailable")
    if result.returncode:
        raise AnalysisError("journal_failed")
    if diagnostics.strip():
        return result.stdout, ["journal_diagnostics_present"]
    return result.stdout, []


def scalar(entry, field):
    value = entry.get(field)
    return value if isinstance(value, str) else ""


def journal_time(entry):
    stamp = scalar(entry, "__REALTIME_TIMESTAMP")
    if not re.fullmatch(r"[0-9]{1,18}", stamp):
        return None
    try:
        epoch = datetime(1970, 1, 1, tzinfo=timezone.utc)
        return (epoch + timedelta(microseconds=int(stamp))).isoformat().replace("+00:00", "Z")
    except OverflowError:
        return None


def classify(tag, message, priority):
    if tag in LOGIN_TAGS:
        for name, pattern in LOGIN_EVENTS:
            if pattern.search(message):
                return name
    for name, pattern in SYSTEM_EVENTS:
        if pattern.search(message):
            return name
    if priority in PRIORITIES[:4]:
        return "error"
    if priority == "warning":
        return "warning"
    return None


def journal_records(raw, limit):
    lines = raw.splitlines()
    malformed = 0
    records = []
    for line in lines[-limit:]:
        try:
            entry = json.loads(line)
        except (ValueError, RecursionError):
            entry = None
        if not isinstance(entry, dict):
            malformed += 1
            continue
        value = scalar(entry, "PRIORITY")
        priority = PRIORITIES[int(value)] if len(value) == 1 and value in "01234567" else "unknown"
        message = scalar(entry, "MESSAGE")
        event = classify(scalar(entry, "SYSLOG_IDENTIFIER"), message, priority)
        records.append((priority, event, journal_time(entry), None, bool(message)))
    if malformed and not records:
        raise AnalysisError("invalid_journal_output")
    return records, len(lines) > limit, malformed


def read_file_tail(path):
    try:
        if not stat.S_ISREG(path.stat().st_mode):
            raise AnalysisError("unsupported_file")
        flags = os.O_RDONLY | getattr(os, "O_NONBLOCK", 0) | getattr(os, "O_BINARY", 0)
        with os.fdopen(os.open(path, flags), "rb") as stream:
            info = os.fstat(stream.fileno())
            if not stat.S_ISREG(info.st_mode):
                raise AnalysisError("unsupported_file")
            start = max(0, info.st_size - MAX_FILE_BYTES)
            prefix = int(start > 0)
            stream.seek(start - prefix)
            raw = stream.read(info.st_size - start + prefix)
            if len(raw) != info.st_size - start + prefix:
                raise AnalysisError("file_changed")
    except FileNotFoundError:
        raise AnalysisError("file_missing") from None
    except PermissionError:
        raise AnalysisError("permission_denied") from None
    except (OSError, ValueError):
        raise AnalysisError("file_read_failed") from None
    if raw.startswith(b"\x1f\x8b") or b"\x00" in raw:
        raise AnalysisError("unsupported_file")
    if start:
        boundary = raw.find(b"\n")
        if boundary < 0:
            return b"", info.st_size, True
        raw = raw[boundary + 1:]
        return raw, start + boundary, True
    return raw, 0, False


def syslog_records(raw, offset, scope, limit):
    records = deque(maxlen=limit)
    matched = 0
    for line in raw.split(b"\n"):
        position = offset
        offset += len(line) + 1
        text = line.decode("utf-8", errors="replace").strip()
        if not text:
            continue
        match = SYSLOG_LINE.fullmatch(text)
        tag = match["tag"] if match else ""
        if scope == "login" and tag not in LOGIN_TAGS:
            continue
        if scope == "kernel" and tag != "kernel":
            continue
        value = int(match["pri"]) if match and match["pri"] is not None else 192
        priority = PRIORITIES[value % 8] if value < 192 else "unknown"
        message = match["message"] if match else text
        event = classify(tag, message, priority)
        records.append((priority, event, match["time"] if match else None, position, bool(message)))
        matched += 1
    return records, matched > limit


def analyze(args):
    report = {
        "source": args.source, "scope": args.scope, "limit": args.limit,
        "warnings": [],
    }
    if args.source == "journal":
        raw, warnings = read_journal(args)
        records, limited, malformed = journal_records(raw, args.limit)
        report.update(minutes=args.minutes, priority_filter=args.priority, warnings=warnings)
        if malformed:
            report["warnings"].append("malformed_journal_records")
            report["malformed_records"] = malformed
    else:
        path = args.file if args.file is not None else Path(DEFAULT_FILES[args.scope])
        raw, offset, byte_limited = read_file_tail(path)
        records, limited = syslog_records(raw, offset, args.scope, args.limit)
        report["byte_limited"] = byte_limited

    priorities = Counter()
    events = Counter()
    evidence = deque(maxlen=EVIDENCE_LIMIT)
    missing_messages = 0
    for priority, event, timestamp, offset, has_message in records:
        priorities[priority] += 1
        if not has_message:
            missing_messages += 1
        if event:
            events[event] += 1
            item = {"event": event, "priority": priority, "timestamp": timestamp}
            if offset is not None:
                item["byte_offset"] = offset
            evidence.append(item)

    report.update(
        status="ok" if records else "empty", record_limited=limited, scanned=len(records),
        missing_messages=missing_messages, priorities=dict(priorities), events=dict(events),
        evidence=list(evidence),
    )
    return report


def main(argv=None):
    try:
        args = make_parser().parse_args(argv)
        if not 1 <= args.limit <= 1000:
            raise AnalysisError("invalid_arguments")
        if args.source == "journal" and (
            not 1 <= args.minutes <= 10080
            or (args.unit is not None and not UNIT_NAME.fullmatch(args.unit))
        ):
            raise AnalysisError("invalid_arguments")
        report = analyze(args)
        code = 0
    except AnalysisError as error:
        report = {"status": "error", "error": error.code}
        code = 2 if error.code == "invalid_arguments" else 1
    print(json.dumps(report, sort_keys=True))
    return code


if __name__ == "__main__":
    sys.exit(main())
