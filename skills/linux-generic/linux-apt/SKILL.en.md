---
name: linux-apt
description: Safely search, inspect, install, remove, upgrade, autoremove and clean apt packages on openKylin/Debian, list upgradable and security updates, and run an apt health check (index refresh, upgradable count, broken deps, disk space). Every change is simulated and confirmed first.
---

# apt Package Management (linux-apt)

## Description
A safety wrapper around apt (`scripts/main.py`, Python 3 stdlib). The read-only commands are `search`, `show`, `list-upgradable` and `simulate`. The change commands are `update`, `install`, `remove [--purge]`, `upgrade [--full]`, `autoremove` and `clean`, and each one runs simulate → show plan → confirm → execute → log history. `health` produces a Markdown report.

## Usage Scenarios
"Install git", "remove xxx", "any updates / security updates?", "upgrade the system", "clean unused packages", "check apt health / disk space", "what does Could not get lock mean".

## Workflow
1. Pick the subcommand. If the package name is uncertain, `search` and then `show` first.
2. For changes, run without `--yes` first. In non-interactive agents the script prints the plan and exits with 4 (needs confirmation).
3. Tell the user the plan (call out any removals) and get explicit consent.
4. Re-run with `--yes`. Exit code 5 means protected packages would be removed. Only add `--allow-protected` if the user explicitly insists after you explain the risk.
5. Health: `health [--no-update] [--report file]`. Exit codes 0/1/2 = healthy / needs attention / critical.

## Dependencies
None required. `devops-dpkg-build` uses this skill to install build dependencies.

## Outputs
Query results, change plans, execution results (`--json` available), the health report, and `~/.local/state/openkylin-skills/linux-apt/history.jsonl`.

## Notes
Never ask for or store sudo passwords; non-interactive runs use `sudo -n`. Never bypass signature checks. Keep local conffiles. Be careful with full-upgrade. License: MulanPSL-2.0.
