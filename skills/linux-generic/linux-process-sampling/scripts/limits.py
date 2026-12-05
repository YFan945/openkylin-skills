"""Sample the visible cgroup v2 ancestors of one PID on the local host."""
import math
import re
import time
from pathlib import Path

import observe
from observe import JsonArgumentParser, SamplingError, emit, run_sampling, stat


def location(pid):
    target = observe.PROC / str(pid)
    member = next((s[3:] for s in (target / "cgroup").read_text().splitlines()
                   if s.startswith("0::")), None)
    if member is None or not member.startswith("/") or ".." in Path(member).parts:
        raise SamplingError("cgroup_unavailable", "no visible unified cgroup path in this namespace")
    for line in (observe.PROC / "self/mountinfo").read_text().splitlines():
        mount, fs = line.split(" - ", 1)
        if fs.split()[0] != "cgroup2":
            continue
        root, point = [Path(re.sub(r"\\([0-7]{3})", lambda m: chr(int(m[1], 8)), s))
                       for s in mount.split()[3:5]]
        if Path(member).is_relative_to(root):
            leaf = point / Path(member).relative_to(root)
            if leaf.is_dir():
                return leaf, point
    raise SamplingError("cgroup_unavailable", "target cgroup is outside the visible cgroup2 mount")


def read(path, name):
    try:
        return (path / name).read_text().strip()
    except OSError:
        return None


def counters(path, filename):
    raw = read(path, filename)
    return {k: int(v) for k, v in (line.split() for line in raw.splitlines())} if raw else {}


def measure(leaf, mount):
    result = {}
    path = leaf
    while True:
        result[str(path)] = {
            "cpu.max": read(path, "cpu.max"), "cpu.weight": read(path, "cpu.weight"),
            "memory.max": read(path, "memory.max"), "memory.high": read(path, "memory.high"),
            "cpu.stat": counters(path, "cpu.stat"), "memory.events": counters(path, "memory.events")}
        if path == mount:
            return result
        path = path.parent


def sample_limits(pid, seconds):
    target = observe.PROC / str(pid)
    try:
        start = stat(target)["start"]
        scope = location(pid)
        before = measure(*scope)
        begin = time.monotonic()
        time.sleep(seconds)
        after = measure(*scope)
        if start != stat(target)["start"] or location(pid) != scope:
            raise SamplingError("target_changed", "target changed identity or cgroup during observation")
    except FileNotFoundError as error:
        raise SamplingError("target_unavailable", str(error)) from error
    for level, values in after.items():
        for key in ("cpu.stat", "memory.events"):
            old = before[level][key]
            values[key + ".delta"] = {k: v - old[k] for k, v in values.pop(key).items()
                                      if k in old}
    emit(dict(pid=pid, seconds=round(time.monotonic() - begin, 3), levels=after))


def main(argv=None):
    p = JsonArgumentParser(description=__doc__)
    p.add_argument("pid", type=int)
    p.add_argument("--seconds", type=float, default=2)
    args = p.parse_args(argv)
    if args.pid <= 0:
        p.error("pid must be positive")
    if not math.isfinite(args.seconds) or args.seconds <= 0:
        p.error("seconds must be finite and positive")
    return run_sampling(sample_limits, args.pid, args.seconds)


if __name__ == "__main__":
    raise SystemExit(main())
