---
name: astron-rpa-linux-runbook
description: Runbook for deploying and troubleshooting Astron Agent + AstronRPA on openKylin/Linux (including UKUI Wayland/wlcom): server compose architecture and ports, running the Python engine, A/B/C/D Linux availability tiers for the 300+ native atoms backed by source-code evidence, the Script.module main(**kwargs) extension contract, replacing scrot/pynput with grim/wtype/ydotool on Wayland, session-activity gating, and multi-architecture limits. Use when installing AstronRPA on openKylin, checking whether an atom works on Linux, extending RPA via Script.module, debugging Wayland capture/input failures, or planning an unattended RPA worker.
metadata:
  openclaw:
    os: ["linux"]
x-astron-category: devops
x-astron-runtime: linux
---

# AstronRPA on openKylin/Linux Runbook

## Description

The official AstronRPA desktop client targets Windows primarily, several
engine atoms only have an X11 path on Linux, and openKylin 2.0 defaults to
UKUI Wayland (wlcom, wlroots-based). This skill is a sourced, bounded,
actionable runbook for running the open-source stack on openKylin:

1. **Deployment**: compose architecture of Astron Agent + Casdoor + the RPA
   backend (+ optional RagFlow), ports, and security baseline;
2. **Engine**: running the Python engine (300+ atoms) inside an openKylin
   graphical session;
3. **Capability tiers**: A (cross-platform) / B (Linux path exists but
   X11/external-tool limited) / C (Windows-bound) / D (cloud services) for
   all 25 engine components, from source evidence;
4. **Extension contract**: how `Script.module` imports modules and calls
   `main(**kwargs)`;
5. **Three Wayland pitfalls**: capture (scrot→grim), injection
   (pynput→wtype/ydotool), and session activity (inactive sessions revoke
   evdev; recover with `loginctl activate`);
6. **Multi-architecture**: the official RISC-V scope and architecture-neutral
   design of this skill suite.

## Use Cases

- First deployment of Astron Agent + RPA on openKylin 2.0; planning an
  unattended worker
- Checking whether an atom works on Linux/Wayland before writing a module
- Debugging silent `System.screen_shot` failures or dead `Gui.*` keystrokes
- Assessing ARM64/RISC-V/LoongArch feasibility

## Contents

| Document | Content |
|---|---|
| [references/linux-deployment.md](references/linux-deployment.md) | Architecture, compose deployment, engine execution, Script.module contract, architectures, security |
| [references/atom-capability-matrix.md](references/atom-capability-matrix.md) | Static scan of 25 components, A/B/C/D tiers, per-atom conclusions, real-machine checklist |
| [references/unattended-patterns.md](references/unattended-patterns.md) | Copy-ready patterns: CI overnight GUI regression, fleet read-only inspection, native Script.module integration (with KYSDK lock inhibit) |
| [references/agent-dialogue-orchestration.md](references/agent-dialogue-orchestration.md) | Conversational orchestration for non-technical users: exit-code→dialogue mapping, four-lane happy/sad sequence diagrams, privacy and least-intrusion rules |
| [references/real-machine-verification.md](references/real-machine-verification.md) | Read-only verification matrix on openKylin 3.0/kylin-wlcom, defects found and fixed, remaining gaps |
| [references/skillhub-e2e-verification.md](references/skillhub-e2e-verification.md) | End-to-end local Agent+SkillHub deployment and publish/scan/CLI-install/run verification, with real pitfalls |

## Suite layout

```
This runbook (deploy/troubleshoot)
   ├─ before runs: linux-capture-injection-probe
   ├─ pre-action: linux-session-health-check
   └─ post-action: linux-ui-visual-verify
```

## Sources & Boundaries

- Based on `github.com/iflytek/astron-agent` and
  `github.com/iflytek/astron-rpa` main-branch sources and official docs
  (read 2026-09-28), the SkillHub protocol at
  `gitee.com/i-flytek-op/skillhub`, and upstream man pages/issues for
  grim/wtype/ydotool;
- Tiers are **static source evidence**, not per-atom dynamic runs on
  openKylin — a real-machine checklist is attached and should be completed
  before production/demo use;
- Upstream changes may alter behavior; re-check the target version.

## Related Skills

`linux-capture-injection-probe`, `linux-session-health-check`,
`linux-ui-visual-verify`. Documentation-only skill, no runtime dependencies.

## Compatibility

openKylin 2.0 (UKUI Wayland/wlcom and X11); Wayland guidance applies to
wlroots-family distributions generally; server deployment targets the
officially supported Linux/amd64/arm64 compose environments.
