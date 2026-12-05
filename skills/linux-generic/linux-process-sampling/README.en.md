# Linux Process-Tree Resource Sampling

[中文](README.md) | English

Reads procfs and cgroup v2 on a target Linux instance to inspect process-tree memory, process activity timelines, thread wait channels, and cgroup throttling. Uses only the Python 3.9+ standard library and reads data under the caller's existing privileges.

## CLI Commands

Run from this skill directory (replace `PID` with the target process ID, or pass the script's absolute path when running from another directory):

| Command | Parameters |
| --- | --- |
| `python3 scripts/observe.py group PID` | `PID` is the root of the process tree. Reading PSS requires permission to access each member's `smaps_rollup`. |
| `python3 scripts/observe.py capture --pid PID --seconds 6 --interval 0.2` | `--pid` specifies the root process (omit to sample all visible processes). Defaults: `--seconds 10`, `--interval 1`, `--top 5`. |
| `python3 scripts/observe.py wait PID --samples 6 --interval 0.3` | Defaults: `--samples 5`, `--interval 0.5`. |
| `python3 scripts/limits.py PID --seconds 2` | Default: `--seconds 2`. Requires a visible cgroup v2 mount and relevant controllers. |

PIDs, top limits, and sample counts must be positive integers; time parameters must be positive finite seconds.

## Success Output

| Mode | Stdout Format | Key Fields |
| --- | --- | --- |
| `group` | One JSON object | `root`, `scope`, `initial_count`, `same_tree_at_end`, `members` (`pid`, `parent`, `start` in clock ticks, `name`, `rss_kib`, `pss_kib`), `pss_readable`, and `pss_measured_kib` (`null` if none readable). |
| `capture` | One JSON object per line (JSONL) | First line has `event=ready` with `scope`, `baseline_count`, and I/O accounting note. Subsequent lines include `t` (seconds since baseline), `scope_root` (`pid`, `state`, `wchan`, or `null`), `observed_enter`, `observed_leave`, `visible`, and `io_readable`. |
| `wait` | One JSON array | Each entry has `tid`, `start`, `name`, `state`, `wchan`, and `observations`. A single TID may appear multiple times if its state or wait channel changes (`?` or `0` means undetermined). |
| `limits.py` | One JSON object | `pid`, `seconds`, and `levels` keyed by cgroup path up to the visible mount root, with `cpu.max`, `cpu.weight`, `memory.max`, `memory.high` (`null` if unreadable), plus `cpu.stat.delta` and `memory.events.delta`. |

In `capture`, `cpu`, `reads`, `writes`, and `memory` rank active processes by absolute delta of CPU %, storage read/write bytes, and RSS KiB (`null` for unreadable I/O). `100%` CPU corresponds to roughly one logical core. Parent processes may inherit reaped children's I/O counters, so avoid double-counting across a tree.

In `limits.py`, `cpu.max` quota and period are in microseconds; dividing a finite quota by the period yields logical core equivalents. Check `nr_throttled` and `throttled_usec` deltas at the same level for throttling during the window (ancestor groups may include other processes).

## Exit Codes & Errors

Exit code `0` indicates success (`--help` prints text help and exits `0`). Exit code `1` indicates environment or sampling errors; `2` indicates invalid arguments. Errors are written to stdout as JSON:

```json
{"status":"error","error":{"code":"target_unavailable","message":"target exited or is unreadable"}}
```

| `error.code` | Meaning |
| --- | --- |
| `invalid_arguments` | Missing, malformed, out-of-range, or platform-unsupported arguments. |
| `unsupported_platform` | Current environment is not Linux. |
| `procfs_unavailable` | `/proc/self/stat` is unavailable. |
| `target_unavailable` | Target does not exist, has exited, or cannot be read. |
| `target_changed` | Target PID identity or cgroup changed during sampling. |
| `cgroup_unavailable` | No visible cgroup v2 path or mount for the target. |
| `read_failed` | Failed to read required system files. |
| `invalid_system_data` | Required system data had an unexpected format. |

If `capture` fails mid-run, the last line is an error object while earlier lines remain valid partial timeline records. Callers should check both the exit code and the last line.

## Regression Tests

Run from this skill directory: `python3 -B -m unittest discover -s tests -v`. Tests cover synthetic procfs/cgroup v2 trees as well as Linux smoke tests against real processes. See [testing.md](references/testing.md) for post-install and environment verification records.
