"""Read Linux procfs. All sizes in KiB unless the field specifies bytes."""
import argparse
import json
import math
import os
import sys
import time
from collections import Counter
from pathlib import Path


PROC = Path("/proc")


class SamplingError(Exception):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


def emit(data):
    print(json.dumps(data, ensure_ascii=True), flush=True)


def emit_error(code, message):
    emit({"status": "error", "error": {"code": code, "message": message}})


class JsonArgumentParser(argparse.ArgumentParser):
    def error(self, message):
        emit_error("invalid_arguments", message)
        raise SystemExit(2)


def run_sampling(action, *args):
    try:
        if sys.platform != "linux":
            raise SamplingError("unsupported_platform", "Linux procfs is required")
        if not (PROC / "self/stat").is_file():
            raise SamplingError("procfs_unavailable", "cannot find /proc/self/stat")
        action(*args)
    except SamplingError as error:
        emit_error(error.code, str(error))
    except OSError as error:
        emit_error("read_failed", str(error))
    except OverflowError:
        emit_error("invalid_arguments", "sampling duration exceeds platform limits")
        return 2
    except ValueError as error:
        emit_error("invalid_system_data", str(error))
    else:
        return 0
    return 1


def stat(path):
    data = (path / "stat").read_text(errors="replace")
    end = data.rindex(")")
    fields = data[end + 2:].split()
    if len(fields) < 22:
        raise ValueError(f"incomplete procfs stat for {path.name}")
    page_kib = os.sysconf("SC_PAGE_SIZE") // 1024
    return dict(pid=int(path.name), name=data[data.index("(") + 1:end],
                state=fields[0], parent=int(fields[1]), start=int(fields[19]),
                ticks=int(fields[11]) + int(fields[12]), rss=int(fields[21]) * page_kib)


def fields(path, keys):
    result = {}
    try:
        for line in path.read_text().splitlines():
            key, _, value = line.partition(":")
            if key in keys:
                result[key] = int(value.split()[0])
    except (OSError, ValueError):
        pass
    return result


def snapshot():
    rows = {}
    for entry in PROC.iterdir():
        if entry.name.isdecimal():
            try:
                row = stat(entry)
                if row["pid"] != os.getpid():
                    rows[row["pid"]] = row
            except (OSError, ValueError, IndexError):
                continue
    return rows


def tree(rows, root):
    children = {}
    for row in rows.values():
        children.setdefault(row["parent"], []).append(row["pid"])
    selected = {}
    pending = [root]
    while pending:
        pid = pending.pop()
        if pid in rows and pid not in selected:
            selected[pid] = rows[pid]
            pending.extend(children.get(pid, ()))
    return selected


def check_root(rows, pid, start=None):
    if pid not in rows:
        raise SamplingError("target_unavailable", "target exited or is unreadable")
    if start is not None and rows[pid]["start"] != start:
        raise SamplingError("target_changed", "target changed identity during observation")
    return rows[pid]["start"]


def group(pid):
    rows = snapshot()
    start = check_root(rows, pid)
    members = []
    initial = tree(rows, pid)
    for row in initial.values():
        path = PROC / str(row["pid"])
        mem = fields(path / "smaps_rollup", {"Pss", "Rss"})
        try:
            if stat(path)["start"] != row["start"]:
                continue
        except (OSError, ValueError):
            continue
        members.append(dict(pid=row["pid"], parent=row["parent"], start=row["start"],
                            name=row["name"], rss_kib=mem.get("Rss", row["rss"]),
                            pss_kib=mem.get("Pss")))
    final = snapshot()
    check_root(final, pid, start)
    def identities(group):
        return {(p, r["parent"], r["start"]) for p, r in group.items()}
    stable = identities(initial) == identities(tree(final, pid))
    values = [m["pss_kib"] for m in members if m["pss_kib"] is not None]
    emit(dict(scope="visible PID tree", root=pid, members=members, initial_count=len(initial),
              same_tree_at_end=stable,
              pss_readable=len(values), pss_measured_kib=sum(values) if values else None))


def sample(pid, start):
    rows = snapshot()
    if pid is not None:
        check_root(rows, pid, start)
        rows = tree(rows, pid)
    for row in rows.values():
        row.update(fields(PROC / str(row["pid"]) / "io", {"read_bytes", "write_bytes"}))
    return {(r["pid"], r["start"]): r for r in rows.values()}


def wait_channel(path):
    try:
        return (path / "wchan").read_text().strip() or "?"
    except OSError:
        return "?"


def capture(args):
    ticks = os.sysconf("SC_CLK_TCK")
    steps = max(1, math.ceil(args.seconds / args.interval))
    start = check_root(snapshot(), args.pid) if args.pid else None
    prev = sample(args.pid, start)
    begin = last = time.monotonic()
    emit(dict(event="ready", scope=args.pid or "visible processes", baseline_count=len(prev),
              io_accounting="per-PID counters may include reaped children; do not sum across a tree"))
    for step in range(1, steps + 1):
        deadline = begin + min(step * args.interval, args.seconds)
        time.sleep(max(0, deadline - time.monotonic()))
        curr = sample(args.pid, start)
        now = time.monotonic()
        elapsed = now - last
        changes = []
        for key in curr.keys() & prev.keys():
            row, old = curr[key], prev[key]
            cpu = (row["ticks"] - old["ticks"]) * 100 / ticks / elapsed
            io = {k: row[k] - old[k] if k in row and k in old else None
                  for k in ("read_bytes", "write_bytes")}
            rss = row["rss"] - old["rss"]
            if cpu or rss or any(io.values()):
                changes.append(dict(pid=row["pid"], name=row["name"], cpu_pct=round(cpu, 1),
                                    rss_delta_kib=rss, **io))
        def events(keys, source):
            return [dict(pid=k[0], start=k[1], name=source[k]["name"]) for k in sorted(keys)]
        def top(field):
            matching = [r for r in changes if r[field]]
            return sorted(matching, key=lambda r: (-abs(r[field]), r["pid"]))[:args.top]
        root_state = None
        if args.pid:
            root_state = dict(pid=args.pid, state=curr[(args.pid, start)]["state"],
                              wchan=wait_channel(PROC / str(args.pid)))
        emit(dict(t=round(now - begin, 3), scope_root=root_state,
                  observed_enter=events(curr.keys()-prev.keys(), curr),
                  observed_leave=events(prev.keys()-curr.keys(), prev), cpu=top("cpu_pct"),
                  reads=top("read_bytes"), writes=top("write_bytes"), memory=top("rss_delta_kib"),
                  io_readable=sum("read_bytes" in r for r in curr.values()), visible=len(curr)))
        prev, last = curr, now


def wait_samples(args):
    path = PROC / str(args.pid)
    start = check_root(snapshot(), args.pid)
    counts = Counter()
    for i in range(args.samples):
        check_root(snapshot(), args.pid, start)
        for task in (path / "task").iterdir():
            try:
                row = stat(task)
                counts[(row["pid"], row["start"], row["name"], row["state"], wait_channel(task))] += 1
            except (OSError, ValueError):
                continue
        if i + 1 < args.samples:
            time.sleep(args.interval)
    emit([dict(tid=t, start=s, name=n, state=state, wchan=w, observations=c)
          for (t, s, n, state, w), c in sorted(counts.items())])


def main(argv=None):
    parser = JsonArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="mode", required=True)
    g = subs.add_parser("group")
    g.add_argument("pid", type=int)
    c = subs.add_parser("capture")
    c.add_argument("--pid", type=int)
    c.add_argument("--seconds", type=float, default=10)
    c.add_argument("--interval", type=float, default=1)
    c.add_argument("--top", type=int, default=5)
    w = subs.add_parser("wait")
    w.add_argument("pid", type=int)
    w.add_argument("--samples", type=int, default=5)
    w.add_argument("--interval", type=float, default=0.5)
    args = parser.parse_args(argv)
    for name, value in vars(args).items():
        if isinstance(value, (int, float)) and (
            value <= 0 or isinstance(value, float) and not math.isfinite(value)
        ):
            parser.error(name + " must be finite and positive")
    if args.mode == "capture":
        if not math.isfinite(args.seconds / args.interval):
            parser.error("seconds / interval must be finite")
        return run_sampling(capture, args)
    if args.mode == "group":
        return run_sampling(group, args.pid)
    return run_sampling(wait_samples, args)


if __name__ == "__main__":
    raise SystemExit(main())
