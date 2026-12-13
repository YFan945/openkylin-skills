# Linux Log Analysis

[中文](README.md) | English

Read-only log analysis for routine troubleshooting on openKylin/Linux. Reads systemd journal or syslog text files with the caller's current privileges, aggregates severities and common events, and returns structured JSON for AI Agents. Uses Python 3.8+ standard library; live journal mode requires `journalctl` from systemd 236+.

## CLI Interface

Run from this skill directory:

```bash
python3 scripts/log_analysis.py journal --minutes 30 --unit ssh.service
python3 scripts/log_analysis.py journal --scope login --minutes 120
python3 scripts/log_analysis.py journal --scope kernel --priority warning
python3 scripts/log_analysis.py syslog --scope login
python3 scripts/log_analysis.py syslog --file /path/to/syslog --limit 100
```

| Option | Mode | Values |
| --- | --- | --- |
| `--scope` | Both | `system` (default), `kernel`, `login` |
| `--limit` | Both | Maximum latest matching records to retain (1–1000, default 200) |
| `--minutes` | `journal` | Relative lookback window in minutes (1–10080, default 60) |
| `--unit` | `journal` | Exact `.service` unit name (ASCII alphanumeric and `@_.:-`, starting with alphanumeric) |
| `--priority` | `journal` | `emerg`, `alert`, `crit`, `err`, `warning`, `notice`, `info`, `debug` (includes selected level and more severe; omitted reads all levels) |
| `--file` | `syslog` | Explicit local regular text log file. Defaults by scope to `/var/log/syslog`, `/var/log/kern.log`, or `/var/log/auth.log`. |

Journal mode reads system logs accessible to the current account (`_TRANSPORT=kernel` for kernel scope; SSH, PAM, and session manager identifiers for login scope) with a 15-second timeout. Syslog mode reads only the trailing ~1 MiB of the target file in order, supporting traditional syslog and rsyslog ISO timestamps. Missing PRI values map to `unknown`. Rotated/compressed archives must be prepared as plain text separately.

## JSON Output & Exit Codes

| Field | Description |
| --- | --- |
| `status` | `ok` (valid records found), `empty` (no matching records), or `error` (execution failed) |
| `source`, `scope`, `limit` | Source, scope, and record cap on success (`journal` also includes `minutes` and `priority_filter`) |
| `scanned`, `priorities`, `events` | Valid record count, severity counts, and event counts (each record maps to at most one event) |
| `record_limited`, `byte_limited` | Whether matching records were truncated by `--limit`, and whether syslog read only the trailing byte window |
| `missing_messages`, `warnings` | Count of records without classifiable messages, plus collection diagnostics (`malformed_records` is included if invalid journal lines were skipped) |
| `evidence` | Up to 20 most recent classified events in read order with `event`, `priority`, `timestamp` (UTC for journal), and zero-based `byte_offset` for syslog (`null` if timestamp unparseable) |
| `error` | Stable error code on failure |

Recognized events include `login_failed`, `login_accepted`, `session_opened`, `session_closed`, `out_of_memory`, `storage_io_error`, `disk_full`, `process_crash`, and `service_failure`. Other severe records fall back to `error` or `warning`.

Exit code `0` indicates success (including `empty`); `2` returns `invalid_arguments`; `1` returns collection/parse errors (`journalctl_missing`, `journal_unavailable`, `permission_denied`, `journal_timeout`, `journal_failed`, `invalid_journal_output`, `file_missing`, `unsupported_file`, `file_changed`, `file_read_failed`).

## Agent Usage Example

When a user asks "How many SSH login failures occurred in the past two hours?", after confirming the local unit is `ssh.service`, the Agent runs `python3 scripts/log_analysis.py journal --scope login --minutes 120 --unit ssh.service`, reports `events.login_failed` with evidence timestamps, and notes whether `record_limited` is true. If journal is unavailable, it can fall back to authorized syslog files and explain the trailing-window scope.

## Permissions & Data Scope

The script reads local logs under the current user's privileges with no network requests, persistent writes, privilege escalation, or system changes. JSON output contains only fixed categories, counts, timestamps, and offsets—preventing usernames, IPs, hostnames, credentials, and raw log bodies from leaking to the Agent.

## Testing

```bash
python3 -m unittest discover -s tests -v
```

Tests cover syslog events, concurrent truncation, and live journalctl filters for login identifiers, kernel messages and service units. See the [validation notes](references/testing.md) for offline installation and KylinBot checks.

References: [journalctl manual](https://www.freedesktop.org/software/systemd/man/latest/journalctl.html) and [systemd.time](https://www.freedesktop.org/software/systemd/man/latest/systemd.time.html).
