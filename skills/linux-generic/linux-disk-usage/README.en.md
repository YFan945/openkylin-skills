# Linux Disk Usage Analysis

[中文](README.md) | English

Read-only filesystem capacity and directory usage diagnostics for openKylin/Linux. The script uses the Python 3.8+ standard library and Linux `/proc/self`, runs with the caller's current privileges, and outputs JSON to stdout.

## CLI Interface

Run from this skill directory:

```bash
python3 scripts/disk_usage.py usage
python3 scripts/disk_usage.py usage --path /var/log
python3 scripts/disk_usage.py scan --path /var/log --top 10
python3 scripts/disk_usage.py scan --path '/data/project files' --max-entries 100000 --timeout 60
```

| Command / Option | Description |
| --- | --- |
| `usage` | Lists mount points visible in the current mount namespace. The overview filters common network and kernel pseudo filesystems while keeping local filesystems, overlay, tmpfs, etc. |
| `usage --path PATH` | Queries the mount point that actually contains `PATH`, including network filesystems or types filtered from the overview. |
| `scan --path PATH` | Scans the starting directory, aggregating direct subdirectories and regular files at all depths. |
| `scan --top N` | Returns at most `N` entries in each ranking list (1–100, default 10). |
| `scan --max-entries N` | Inspects at most `N` directory entries (1–1000000, default 200000). |
| `--timeout SECONDS` | Collection timeout per command (1–300 seconds, default 30). Returns an error on timeout. |

`PATH` must be an absolute Linux path and supports spaces and non-ASCII filenames. An explicit starting path resolves symlinks according to OS rules. The `path` field in scan output reflects the actual opened directory path.

## JSON Output & Exit Codes

| Field | Description |
| --- | --- |
| `status` | `ok` (complete), `empty` (no matching mount points in overview), `partial` (usable partial result with limits/errors), or `error` (failed). |
| `mode`, `path` | Command name and target path on success or partial result (`path` is `null` in overview mode). |
| `volumes` | Mount-point rows for `usage`: `mount`, `filesystem`, `total_bytes`, `used_bytes`, `available_bytes`, `used_percent`, `inodes_total`, `inodes_used`, `inodes_available`, `inodes_used_percent`. |
| `issues` | Per-mount query issues for `usage`, each with `mount` and `error`. |
| `top_directories`, `top_files` | Rankings for `scan`, each with `path` and `allocated_bytes`, sorted descending by allocated bytes then path. |
| `allocated_bytes` | Total allocated space counted by `scan` in scope, including the starting directory itself. |
| `top`, `max_entries`, `entries_scanned`, `entry_limit_reached` | Ranking limit, scan budget, entries actually inspected, and whether remaining entries were skipped due to the budget. |
| `skipped_mounts`, `skipped_symlinks`, `skipped_hardlinks`, `walk_errors` | Counts of skipped sub-mounts, symlinks, duplicate hardlinks, and walk errors grouped by error code. |
| `error` | Stable error code when `status` is `error`. |

Exit code `0` corresponds to `ok`, `empty`, and `partial`; `2` corresponds to `invalid_arguments`; `1` corresponds to collection failures (`unsupported_platform`, `mount_table_unavailable`, `invalid_mount_table`, `mount_id_unavailable`, `mount_table_changed`, `path_missing`, `not_directory`, `permission_denied`, `symlink_loop`, `entry_changed`, `io_error`, `timeout`). Use `--help` for plain-text help.

### Accounting Rules

- Capacity comes from Linux filesystem statistics (`used = total - free`; `available` uses unprivileged available blocks; `used_percent` is `ceil(used / (used + available))`). Inode fields are `null` when unavailable or invalid. The same filesystem mounted at multiple mount points is shown per mount point.
- Rankings measure allocated space via `st_blocks × 512`, including directory blocks. Sparse files may have smaller allocated size than logical size. Hardlinks are deduplicated by `(st_dev, st_ino)` and attributed to the first path encountered. Copy-on-write or shared blocks can affect attribution.
- Scans skip sub-mounts using the startup mount table (including bind mounts on the same device) and detect cross-filesystem entries via device ID. Only readable directories and regular files are counted; symlinks and special files are skipped.
- Directory results are bounded by permissions and entry budget; file and directory rankings overlap. Filesystem usage may also include reserved blocks, metadata, snapshots, and deleted-but-open files.

## Agent Usage Example

When a user asks "Writing to `/var/log` fails with disk full — what is using the space?", the Agent runs `usage --path /var/log` first to report the mount point, available bytes, and inodes from `volumes[0]`, then runs `scan --path /var/log --top 5` to list the largest entries by `allocated_bytes`. If `partial` is returned, the Agent reports `walk_errors` and `entry_limit_reached` to clarify coverage.

## Permissions & Data Scope

The script reads mount metadata and file stat info via local kernel interfaces under the caller's privileges. It performs no privilege escalation, file content reads, uploads, or cleanup. File paths may contain personal information; Agents should restrict paths and disclosure to the user's authorized scope.

## Testing

```bash
python3 -m unittest discover -s tests -v
```

Linux tests check the filesystem overview against statvfs and interrupt a blocking call with SIGALRM. They also cover scan budgets, links, sparse files, and mount boundaries. See the [validation notes](references/testing.md) for offline installation and KylinBot checks.
