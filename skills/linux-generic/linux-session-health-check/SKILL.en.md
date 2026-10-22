---
name: linux-session-health-check
description: Pre-flight health gate for unattended/remote automation on a Linux graphical session. Reads Active/State/LockedHint/Type/Class via loginctl, recovers a backgrounded session with "loginctl activate" (injected events are paused/revoked by logind otherwise), and uses the actual screen capture as ground truth for lock-screen detection — the shot is handed to a multimodal Agent by default, with optional grim (Wayland/wlroots, including openKylin UKUI wlcom), xwd (X11), dHash or RPA CV paths. Use for unattended test pre-checks, lock-screen detection, unreliable LockedHint, swallowed hotkeys/events, inactive sessions, VT-switch recovery, headless desktop automation, AstronRPA preconditions, or loginctl activate.
metadata:
  openclaw:
    os: ["linux"]
    requires:
      bins: ["loginctl", "python3"]
x-astron-category: devops
x-astron-runtime: linux
---

# Linux Unattended Session Health Check

## Description

Before unattended tests, remote input injection, or desktop RPA (including
AstronRPA), **verify that the target graphical session is in the foreground,
unlocked, and that the input path is alive**; recover when it is not.

Key facts:

1. `Active` / `LockedHint` from `loginctl` **cannot decide the lock state on
   their own**: `LockedHint` is only a hint the desktop reports via
   `SetLockedHint()`. Idle auto-lock in some desktop environments does not
   update it, so `LockedHint=no` does not rule out a locked screen.
2. When a session leaves the foreground, logind pauses/revokes its input
   devices (`PauseDevice`; directly opened evdev fds are revoked), so
   **injected events are dropped** — this affects custom evdev/uinput
   injectors, ydotool, and AstronRPA `Gui.*` atoms (pynput on Linux).
   Recovery is `loginctl activate <session>`, and the injector must reopen
   any device/uinput fds it held before deactivation.
3. **The screen picture is the ground truth.** By default the capture is
   handed to a multimodal Agent for lock/no-lock judgement; a dHash baseline
   path and the native RPA `CV.is_image_exist` path are also provided.
4. The skill ships the complete check → decide → recover sequence, output
   contract, and exit codes. It is desktop-agnostic and works on any Linux
   desktop used for unattended tests (Wayland or X11). openKylin 2.0 UKUI
   uses wlcom, a wlroots-based Wayland compositor, where the grim path
   applies.

## Use Cases

- Environment self-check before unattended UI automation / real-machine
  regression (a pipeline gate)
- Precondition for AstronRPA flows and critical steps
- Diagnosing intermittently "vanishing" hotkey/mouse events over
  evdev/uinput/ydotool/pynput
- Recovering after VT switches, idle lock, or display sleep
- Periodic health inspection of a fleet of test desktops

Not for ssh/tty/remote-protocol sessions (`Remote=yes`, no local seat).

## Verdict Model

| Verdict | Criteria | Default action | Exit |
|---|---|---|---|
| `HEALTHY` | `Active=yes`, picture judged as desktop | proceed | 0 |
| `INACTIVE` | session exists but `Active=no` | report only; `--recover` runs `loginctl activate` | 2 |
| `LOCKED` | foreground session, picture judged as lock screen | abort; `--unlock` (dhash mode) tries `loginctl unlock-session` | 1 |
| `RECOVERED` | was inactive, recovered and re-checked | proceed | 3 |
| `NEEDS_VISUAL` | foreground confirmed, capture succeeded, awaiting visual decision | **do not proceed**; caller reads the shot (exit 4) | 4 |
| `UNKNOWN` | capture impossible, remote session, missing environment | do not proceed; see `note` (exit 4) | 4 |

## Relation to Native AstronRPA

`scripts/session_guard.py` uses only the Python standard library and has two
equivalent entry forms:

1. Agent/CLI orchestration (commands below; JSON output + shot path);
2. Native RPA form: the `Script.module` atom imports the module and calls
   `main(**kwargs)`:

   ```python
   from session_guard import main
   result = main(recover=True, lock_mode="agent")
   # dict: verdict / exit_code / session / active / shot / note ...
   ```

   Typical flow: gate via `System.run_command` or `Script.module` → a
   multimodal node reads `shot` to decide lock state → business atoms
   (`Gui.*`/`CV.*`) → post-action verification with the
   `linux-ui-visual-verify` skill.

> Note: AstronRPA engine's `System.screen_shot` calls `scrot` on Linux and
> `Gui.*` falls back to `pynput`; both are X11-only. On pure Wayland
> sessions use grim for capture and wtype/ydotool for injection, and both
> depend on the session being Active. See `linux-capture-injection-probe`
> and `astron-rpa-linux-runbook`.

## Prerequisites

- systemd-logind (`loginctl`); `python3` (stdlib only)
- Capture (probe first with `linux-capture-injection-probe`):
  - Wayland (wlroots family, incl. openKylin wlcom/Sway/Hyprland): `grim`;
  - X11: `xwd` (x11-apps) + ImageMagick `convert`.
  - Non-wlroots compositors (KWin/Mutter) do not support wlr-screencopy;
    grim fails with "compositor doesn't support
    wlr-screencopy-unstable-v1" — use compositor-native channels or XDG
    portal.
- Cross-user capture: resolve `XDG_RUNTIME_DIR` and
  `WAYLAND_DISPLAY`/`DISPLAY`; as root the script drops privileges with
  `runuser -u <user>`; activating another user's session requires root or
  polkit (`org.freedesktop.login1.manage`).
- **Running from SSH (no display)**: the script can enumerate and locate the
  seat's graphical session via loginctl (verified on a real openKylin 3.0
  machine), but `/proc/<leader>/environ` may be unreadable under default
  ptrace restrictions — export `XDG_RUNTIME_DIR` (usually `/run/user/<uid>`)
  and `WAYLAND_DISPLAY` (e.g. `wayland-0`, use the actual socket name under
  `/run/user/<uid>/`) explicitly before invoking grim.
- Optional: dHash path needs `python3-pil` plus baselines; the RPA CV path
  needs an AstronRPA environment (opencv-python ships with the engine).
- **Optional proactive prevention (openKylin)**: KYSDK power-management
  provides `kdk_set_inhibit_lockscreen` / `kdk_un_inhibit_lockscreen`
  (`libkylockscreen.h`/`libpowermanager.so`, pkg-config
  `kysdk-powermanagement`, KYSDK ≥ 1.2.0) to suppress auto-lock during a
  run; see [references/kysdk-lock-inhibit.md](references/kysdk-lock-inhibit.md).
  It is openKylin-specific and does not replace this gate (manual lock and
  VT switches still apply).

## Workflow

### 1. Resolve the graphical session

The script first tries the special session id `self`; otherwise it
enumerates sessions and filters `Type=wayland|x11`, `Class=user`, non-empty
`Seat`, `Remote=no`. Multiple candidates require explicit `--session`.

### 2. One-shot gate (default visual mode)

```bash
python3 scripts/session_guard.py --json              # read-only
python3 scripts/session_guard.py --json --recover    # activate if inactive
python3 scripts/session_guard.py -s 3 -u tester \
  --recover --evidence-dir /var/cache/session-guard --json
```

JSON output includes `verdict`, session properties, `shot`, and `note`.
Without `--json` it emits a single `KEY=VALUE` line.

### 3. Visual decision (default primary path)

1. On `NEEDS_VISUAL`, the gate does **not** pass;
2. the Agent opens the image at `shot` and decides: lock/greeter or desktop;
3. desktop → treat as `HEALTHY` (exit 0); lock screen → `LOCKED` (exit 1);
   undecidable → `UNKNOWN`.
4. A grim failure (capture blocked at lock time, unsupported protocol) is
   always `UNKNOWN`, never "locked".

No-LLM automation in AstronRPA: use `CV.is_image_exist` on the grim capture
against a lock-screen template collected locally under `assets/` (real
screenshots are never committed).

### 4. Inactive session → recovery

`--recover` runs `loginctl activate <sid>` and polls up to 10 s for
`Active=yes`. logind revokes evdev fds during inactivity permanently; the
injector must reopen `/dev/input/event*` / uinput fds afterwards and the
script re-captures for a second check.

### 5. Optional dHash path (without a multimodal model)

```bash
bash references/capture-baseline.sh unlocked day1
bash references/capture-baseline.sh locked manual1
python3 scripts/session_guard.py --lock-mode dhash \
  --baseline-dir baselines/ --max-locked-dist 12 --margin 8
```

64-bit dHash Hamming distances to locked/unlocked baselines decide
`LOCKED`/`UNLOCKED`; ambiguous results are `UNKNOWN`. Recollect and
recalibrate after wallpaper/theme/lock-screen/resolution changes. A pure
bash reference implementation is provided in
`references/session-health-check.sh`.

### 6. Lock handling (no auto-unlock by default)

Only reported and aborted by default. `--unlock` (dhash mode) sends
`loginctl unlock-session`, which merely emits the D-Bus `Unlock()` signal;
many lockers ignore it. Otherwise unlock via the injection chain (pass
secrets through environment/key management, never files or logs) or disable
idle lock on test machines; always re-capture afterwards.

## Related Skills

- `linux-capture-injection-probe` — probe grim/xwd/wtype/ydotool channels
- `linux-ui-visual-verify` — post-action screen assertions
- `astron-rpa-linux-runbook` — AstronRPA deployment on openKylin and
  per-atom Linux support

## Outputs

1. JSON (`--json`) or `KEY=VALUE`: verdict, session properties, shot path,
   dHash distances (optional), note;
2. Exit codes: 0 HEALTHY / 1 LOCKED / 2 INACTIVE / 3 RECOVERED /
   4 UNKNOWN (incl. NEEDS_VISUAL);
3. Captures kept in the evidence dir in agent mode (default
   `/tmp/shc-evidence-*`); cleaned in dhash mode unless `--keep-shot`.

## Limits & Notes

1. Read-only unless `--recover`/`--unlock`;
2. Not for `Remote=yes` sessions;
3. Seatless graphical processes (cron/containers) cannot be recovered this
   way — run the automation agent as a systemd user service inside the
   login session;
4. Capture failure is not lock; never guess;
5. Do not trust a single signal; `Active=no` alone is enough for INACTIVE;
6. grim needs wlr-screencopy (openKylin wlcom is wlroots-based);
7. Least privilege: root/polkit only for activating other users' sessions;
   capture always runs as the session owner; never commit passwords;
8. Command syntax follows `man loginctl`, `man 1 grim`, `man 1 xwd` on the
   target system; only property output is parsed.

## References

- [Command reference](references/command-reference.md)
- [Bash reference implementation](references/session-health-check.sh)
- [dHash matcher](references/lockscreen_match.py),
  [baseline capture](references/capture-baseline.sh)
- [openKylin KYSDK lock-screen inhibit (optional prevention)](references/kysdk-lock-inhibit.md)
- Real-machine read-only verification (openKylin 3.0 / kylin-wlcom): see
  `references/real-machine-verification.md` in the `astron-rpa-linux-runbook`
  skill

Authoritative sources:

- `loginctl(1)`: <https://www.freedesktop.org/software/systemd/man/loginctl.html>
- `org.freedesktop.login1(5)`: <https://www.freedesktop.org/software/systemd/man/org.freedesktop.login1.html>
- Desktop integration: <https://systemd.io/WRITING_DESKTOP_ENVIRONMENTS/>
- `grim(1)`: <https://man.archlinux.org/man/extra/grim/grim.1.en>
- `xwd(1)`: <https://manpages.ubuntu.com/manpages/jammy/en/man1/xwd.1.html>
- logind device revocation: <https://lists.freedesktop.org/archives/systemd-devel/2013-September/013258.html>
- openKylin wlcom (wlroots-based): <https://gitcode.com/openkylin>

## Compatibility

- Read-only real-machine verified on **openKylin 3.0 (huanghe) x86_64 / UKUI
  Wayland (kylin-wlcom)** — grim live capture, session auto-discovery over
  SSH, NEEDS_VISUAL gate (2026-09-28; see the runbook skill's verification
  record);
- openKylin 2.0 (x86_64; both UKUI Wayland/wlcom and X11 sessions; pending
  regression); ARM64/RISC-V/LoongArch pending real-machine regression
- Other systemd-logind Linux distributions (Wayland compositor must
  support wlr-screencopy, or use the X11/portal path)
