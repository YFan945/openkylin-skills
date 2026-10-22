---
name: linux-capture-injection-probe
description: Pre-flight probe of screen-capture and input-injection channels for Linux desktop automation. Detects session type (X11/Wayland) and compositor (openKylin wlcom, KWin, Mutter, wlroots family), checks grim/scrot/xwd/portal capture tools and xdotool/wtype/ydotool injectors, /dev/uinput permissions and ydotoold, and emits a JSON channel matrix with recommendations plus an optional --probe-live frame test. Use when choosing capture/injection tools on openKylin/Wayland unattended hosts, debugging scrot/xdotool/pynput failures, provisioning an AstronRPA Linux worker, or verifying grim/wtype/ydotool availability.
metadata:
  openclaw:
    os: ["linux"]
    requires:
      bins: ["python3"]
x-astron-category: devops
x-astron-runtime: linux
---

# Linux Capture / Injection Channel Probe

## Description

Capture and input channels on Linux depend on the **session type and
compositor**; picking the wrong one is the most common silent failure on
Wayland:

- `scrot`, `xdotool`, and pynput are X11-only — they fail or drop global
  events on a pure Wayland session;
- `grim` needs wlr-screencopy and works on wlroots-family compositors (the
  openKylin 2.0 UKUI compositor wlcom is wlroots-based); KWin/Mutter do not
  implement it;
- `wtype` needs the virtual-keyboard protocol (Mutter lacks it); `ydotool`
  uses `/dev/uinput` and is compositor-agnostic but requires its daemon and
  device permissions.

A zero-dependency script inspects the session environment, installed
commands, compositor processes, uinput permissions, and XDG portal
availability, then emits a JSON matrix with recommendations and warnings,
optionally performing a real grim frame test. It is the prerequisite for
`linux-session-health-check` and for adapting the AstronRPA engine on Linux
(`System.screen_shot` uses scrot on Linux; `Gui.*` falls back to pynput).

## Use Cases

- Initializing an unattended test host / AstronRPA worker (capture +
  injection in one probe)
- Migrating automation across openKylin (wlcom), Sway, KDE, and GNOME
- Debugging "no error but the screenshot is black / keystrokes do nothing"
- CI image acceptance: verify grim/wtype/ydotool and permissions

## Workflow

### 1. Static probe

```bash
python3 scripts/probe_channels.py --json
```

The report contains `environment`, `compositor`, `commands.capture`,
`commands.injection`, `uinput`, `portal`, `recommendation`, and `warnings`
(schema `channel-probe/v1`).

### 2. Live frame test (recommended once per host)

```bash
python3 scripts/probe_channels.py --probe-live
```

`live.grim_capture` reports whether a real frame can be grabbed; failure at
lock time or on an unsupported protocol means switching per
`references/channel-matrix.md` (portal or compositor-native channel).

### 3. Follow the recommendation

- X11 → `xwd+convert` (or scrot) + `xdotool`;
- Wayland/wlroots (incl. openKylin wlcom) → `grim` + `wtype` for keys;
  `ydotool` for compositor-agnostic/mouse input (set up ydotoold and uinput
  permissions first);
- non-wlroots Wayland (KWin/Mutter) → compositor DBus/portal capture +
  `ydotool`;
- then run `linux-session-health-check` before critical actions and
  `linux-ui-visual-verify` afterwards.

### 4. In AstronRPA

Call the module entry from a `Script.module` atom:

```python
from probe_channels import main
report = main(probe_live=True)   # 0 = capture channel exists, 4 = none
```

Use it as a boot self-check for a Linux RPA worker image so the engine's
default scrot/pynput path does not silently fail on pure Wayland.

## Outputs & Exit Codes

- stdout: JSON matrix;
- exit 0: at least one capture channel exists; exit 4: none, or
  non-graphical/non-Linux. Missing injectors are warnings only.

## Limits & Notes

1. Strictly read-only: no installs, udev edits, or daemon startup;
2. The portal probe queries a D-Bus property only — no authorization dialog
   is triggered; `--probe-live` tests grim only;
3. Compositor detection via `/proc/*/comm` is a heuristic; `--probe-live`
   is authoritative for protocol support;
4. `uinput.writable=false` means ydotool cannot run yet (input group /
   udev rule / ydotoold required); the skill performs no system changes;
5. Command version strings are recorded as-is (first line, 120 chars), no
   version comparison;
6. Syntax follows `man 1 grim`, `man 1 wtype`, `man 1 ydotool`,
   `man 1 xdotool` on the target system.

## Related Skills

- `linux-session-health-check` — foreground/lock gate after channels are
  chosen
- `linux-ui-visual-verify` — post-action screen assertions
- `astron-rpa-linux-runbook` — per-atom Linux support and deployment

Runtime: Python 3 standard library; all probed commands optional.

## References

- [Channel matrix and engine mapping](references/channel-matrix.md)

Authoritative sources:

- `grim(1)`: <https://man.archlinux.org/man/extra/grim/grim.1.en>
- `wtype`: <https://man.uex.se/1/wtype>
- `ydotool(1)`: <https://manpages.debian.org/experimental/ydotool/ydotool.1>
- KWin protocol limits: <https://bugs.kde.org/show_bug.cgi?id=518354>
- openKylin wlcom (wlroots): <https://gitcode.com/openkylin>

## Compatibility

- Read-only real-machine verified on **openKylin 3.0 (huanghe) x86_64 / UKUI
  Wayland (kylin-wlcom)**: tty session exits 4; the Wayland run recommends
  grim/ydotool and `--probe-live` capture succeeds (2026-09-28; see
  `references/real-machine-verification.md` in the runbook skill);
- openKylin 2.0 (same channel conclusions, pending regression);
  ARM64/RISC-V/LoongArch pending real-machine regression; other
  X11/Wayland Linux distributions
