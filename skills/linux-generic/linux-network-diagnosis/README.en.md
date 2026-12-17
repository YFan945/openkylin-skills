# Linux Network Diagnosis Skill

[中文](README.md) | English

When a user reports "connected to WiFi but cannot open web pages", this skill performs read-only checks on Linux network interfaces, IP addresses, routing tables, and DNS configuration. When the user specifies a target, it can also check name resolution and send a single ICMP ping probe.

## Quick Start

Run from this skill directory using Python 3.9+ standard library (no `sudo` required):

```bash
# Preview planned checks without collecting
python3 scripts/main.py plan

# Read local network state (passive)
python3 scripts/main.py diagnose

# Restrict to a specific interface (replace with an actual interface name)
python3 scripts/main.py diagnose --interface eth0

# Check name resolution and loopback connectivity
python3 scripts/main.py diagnose --active --target localhost
```

Results are written to stdout as JSON. Inspect `diagnosis.findings` first, then check `checks[].evidence` by check ID. For example, if both IPv4 and IPv6 default routes are missing, the report flags outbound routing while noting LAN targets may still be reachable. If a command times out, that check records `timeout` evidence while other checks still complete.

Primary dependency is `ip` (iproute2). DNS configuration falls back across `resolvectl`, `nmcli`, and `/etc/resolv.conf`. Active mode uses `getent` and `ping`. Reports include local addresses and user-specified targets; review locally before sharing.

## Development & Verification

Run automated tests with `python3 -m unittest discover -s tests -v`. The suite has 29 tests. The active loopback test skips when getent or ping is missing. The openKylin VM and Ubuntu WSL2 runs verified local diagnosis, `localhost` probing, and isolated-network fault reporting (`unshare --net`).

In the tested KylinBot 0.7.5 environment, the workspace accesses the skill via `~/.kylinbot/workspace/skills/linux-network-diagnosis/SKILL.md`, and `kylin-bot skills list` verifies discovery. When an allowlist is enabled, add `linux-network-diagnosis` to `[skills].enabled_skills`. The tester confirmed that KylinBot automatically selected this skill on the openKylin VM.

- Agent trigger & usage instructions: [SKILL.md](SKILL.md)
- Parameters, output schema, and fault interpretation: [API Reference](references/api.md)
- Normal/fault test scenarios and verification records: [Testing Record](references/testing.md)
