# Linux systemd Service Management Skill (`linux-systemd`)

[中文](README.md) | English

System-level systemd service management skill for openKylin 2.0 / 3.0 and general Linux distributions, serving as the reference implementation and security baseline for the team's reusable **Plan-Confirm Safety Framework**.

## Core Features

- **Machine-Readable Read-Only Inspection**: Collects deterministic properties via `systemctl show` (`LoadState`, `ActiveState`, `SubState`, `MainPID`, `InvocationID`, `NeedDaemonReload`, `NRestarts`, etc.). `list` prefers `--output=json` on openKylin 2.0/3.0 (systemd 255/259) and automatically falls back to `--plain --no-legend` on older systemd releases.
- **Four-Step Plan-Confirm Safety Loop**:
  1. **Plan**: Binds target, scope, pre-operation state snapshot (`pre_snapshot`), tamper-evident SHA-256 digest, and TTL.
  2. **Confirm**: Requires a single-use HMAC-SHA256 receipt issued by a trusted host (or exact confirmation phrase on a real interactive TTY), **explicitly rejecting model `--yes`/`--force` bypass flags**. Automatically degrades to `export_only` (read-only + manual command export) when no host confirmation gate is configured.
  3. **Verify & Execute**: Validates replay protection, integrity, TTL, policy baseline, and **TOCTOU state drift**; executes allowlisted actions via `shell=False` + `--no-ask-password` with zero silent privilege escalation.
  4. **Readback & Audit**: Mandatory post-execution state readback (including `InvocationID` change verification for `restart`) and `0600` audit logging with IP/MAC/credential redaction.
- **openKylin Adaptation**: Built-in protected service baseline (`ukui-*`, `kylin-wlcom*`, `kylin-session*`, `lightdm*`, `pipewire*`, `pulseaudio*`, `gvfs-*`, `xdg-desktop-portal*`, `fcitx*`, `ibus*`, `NetworkManager*`, `systemd-*`, `dbus*`, `polkit*`, `ssh*`, etc.); auto-detects `/run/user/<uid>/bus` in non-interactive `user` scope; recommends `linux-log-analysis` when services are `failed`.
- **Zero External Dependencies**: Pure Python 3.9+ standard library, self-contained directory, compatible with `install.sh` for OpenClaw, KylinBot, WorkBuddy, and similar hosts.

## Quick Start

Run from this skill directory (or pass the absolute script path); stdout always emits a single UTF-8 JSON document:

```bash
# 1. Probe local systemd version, bus connectivity, and host confirmation gate
python3 scripts/main.py verify-host --scope user

# 2. List failed user-scope services (read-only)
python3 scripts/main.py list --scope user --state failed

# 3. Inspect a single service and diagnostic findings (read-only)
python3 scripts/main.py status --unit my-worker.service --scope user

# 4. Generate a controlled restart plan (no system mutation)
python3 scripts/main.py plan restart --unit my-worker.service --scope user --ttl 180

# 5a. Execute with interactive TTY confirmation (`CONFIRM restart my-worker.service`)
python3 scripts/main.py execute --plan-id <PLAN_ID> --interactive

# 5b. Execute via trusted host/human approval bridge (TTY phrase or zenity GUI dialog issues HMAC receipt)
python3 scripts/host_approver.py init-secret --secret-file ~/.config/openkylin-host/confirm.key
export OPENKYLIN_CONFIRM_SECRET_FILE=~/.config/openkylin-host/confirm.key
python3 scripts/host_approver.py approve --plan-id <PLAN_ID> --ui auto
python3 scripts/main.py execute --plan-id <PLAN_ID> --receipt ~/.local/state/openkylin-skills/linux-systemd/receipts/<PLAN_ID>.receipt.json
```

## Directory Structure

```text
linux-systemd/
├── SKILL.md                           # Skill instructions (Agent entry point)
├── README.md                          # Chinese documentation
├── README.en.md                       # English documentation (this file)
├── config.json                        # Security baseline policy (protected units/allowlist/TTL/timeouts)
├── scripts/
│   ├── __init__.py
│   ├── plan_confirm.py                # Reusable Plan-Confirm safety framework
│   ├── systemd_ops.py                 # systemctl collection, safe subprocess, readback & host probing
│   ├── main.py                        # CLI entry point & unified JSON contract
│   └── host_approver.py               # Reference host/human confirmation bridge (TTY / zenity HMAC issuer)
├── references/
│   ├── api.md                         # CLI interface, JSON schema & error codes
│   ├── plan-confirm-framework.md      # Plan-Confirm framework specification
│   ├── security-baseline.md           # Security baseline & threat model
│   └── testing.md                     # Test matrix & openKylin verification records
└── tests/
    ├── test_contract.py               # CLI contract, input validation & bypass rejection tests
    ├── test_plan_confirm.py           # Plan-Confirm security mechanism tests
    ├── test_systemd_ops.py            # systemd operations, 4-step loop, drift & error tests
    ├── test_host_approver.py          # Reference host approver (TTY / zenity / anti-bypass) tests
    └── test_linux_readonly.py         # Real Linux systemd read-only smoke tests (auto-skipped off Linux)
```

## Installation & KylinBot 0.7.5 Integration

Run from the repository root (supports offline local installation):

```bash
# Install to KylinBot 0.7.5 (install.sh defaults to flat layout for kylin-bot)
bash install.sh --offline . --agent kylin-bot --skill linux-systemd

# Verify discovery
kylin-bot skills list
```

- If KylinBot uses an explicit allowlist, add `linux-systemd` to `[skills].enabled_skills`.
- If previously installed with the legacy nested layout under `~/.kylinbot/workspace/skills/linux-generic/linux-systemd/`, remove the old directory and reinstall with the updated `install.sh` (or pass `--layout flat`).

## Automated Tests & Real-Machine Verification

```bash
# Run all automated tests (from this skill directory)
python3 -m unittest discover -s tests -v

# Run repository UTF-8 (no BOM) encoding check (from repo root)
python3 scripts/check-encoding.py
```

Verified on an openKylin 3.0 (`huanghe`, x86_64, systemd `259`, Python `3.12.2`) VM with full CLI Plan-Confirm loop verification and KylinBot 0.7.5 natural-language E2E testing (openKylin 2.0 and ARM64/LoongArch/RISC-V verification pending). See [testing.md](references/testing.md) for details.

## Documentation Index

- Agent trigger & workflow: [SKILL.md](SKILL.md)
- CLI parameters & JSON contract: [API Reference](references/api.md)
- Reusable confirmation framework: [Plan-Confirm Specification](references/plan-confirm-framework.md)
- Threat model & policy baseline: [Security Baseline](references/security-baseline.md)
- Test cases & openKylin verification: [Testing & Verification](references/testing.md)
