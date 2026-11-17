---
name: linux-ui-visual-verify
description: Post-action screen verification for unattended desktop RPA (including AstronRPA) on Linux. Captures timestamped evidence shots per test case (grim on Wayland, xwd on X11), builds a yes/no/uncertain assertion question for a multimodal Agent, records the verdict, and reports aggregate results; a model-free template path via AstronRPA's native CV.is_image_exist is also documented. Use when confirming a click/input actually took effect, checking that a window or prompt appeared, adding visual assertions to RPA flows, preserving execution evidence, or doing before/after screen comparison.
metadata:
  openclaw:
    os: ["linux"]
    requires:
      bins: ["python3"]
x-astron-category: devops
x-astron-runtime: linux
---

# Linux UI Visual Verification

## Description

An RPA return code means "the call finished", not "the action worked": focus
changes, compositor animations, intercepted popups, or an inactive session
can swallow a seemingly successful click on Wayland. This skill turns
"did it work?" into an auditable assertion loop:

1. `capture` — shot via the session channel (grim / xwd+convert) written to
   `<evidence-root>/<case>/<timestamp>/shot.png` with `manifest.json`;
2. `prepare` — emits `assertion.json` (shot path, question,
   yes/no/uncertain, expectation) for a multimodal Agent;
3. the Agent views the image; `record` writes verdict + note back;
4. `report` — aggregates pass/fail/pending counts (exit 1 if any `no`).

The script only collects and tracks evidence; **the image judgement is done
by the multimodal Agent**. Without an LLM, use the native AstronRPA
`CV.is_image_exist` atom (see references). Standard library only; the module
exposes `main(**kwargs)` for `Script.module`.

## Use Cases

- Confirming effect after critical RPA steps (window opened, checkbox
  toggled, error shown)
- before/after comparison
- CI failure evidence (shots + structured manifest attached to reports)
- Final verification when an accessibility tree (AT-SPI) is unavailable or
  the UI is self-drawn

## Prerequisites

- `python3` (stdlib); capture tools: `grim` (Wayland) or `xwd`+`convert`
  (X11) — probe with `linux-capture-injection-probe`;
- Run inside the graphical session; judge: multimodal Agent or RPA `CV.*`.

## Workflow

```bash
python3 scripts/visual_verify.py capture --root ./evidence \
  --case network-enable --tag before --question "Is the network switch off?"
# ... perform the RPA action ...
python3 scripts/visual_verify.py capture --root ./evidence \
  --case network-enable --tag after --question "Is the network switch on and connected?"
python3 scripts/visual_verify.py prepare --root ./evidence \
  --case network-enable --expect yes
python3 scripts/visual_verify.py record --root ./evidence \
  --case network-enable --verdict yes --note "highlighted, SSID connected"
python3 scripts/visual_verify.py report --root ./evidence
```

`--region X,Y,W,H` crops via `grim -g` or ImageMagick `-crop`.

In AstronRPA:

```python
from visual_verify import main
main(action="capture", case="network-enable", tag="after", question="...")
main(action="record", case="network-enable", verdict="yes")
```

## Outputs

- Per-case timestamped `shot.png` + `manifest.json` (+ optional
  `assertion.json`), `latest.json` pointer;
- `report` JSON with yes/no/uncertain/pending/total;
- Exit codes: 0 success; 4 parameter/environment error; 1 when report
  contains any `no`.

## Limits & Notes

1. The script never judges image content; `uncertain` is a first-class
   result that triggers re-capture/human review, never blind retries;
2. Capture failure errors out explicitly — no empty evidence;
3. Evidence may contain usernames/hostnames/window content: keep local,
   exclude from VCS (`evidence/` git-ignored), crop before sharing;
4. Region coordinates are resolution/scale specific;
5. Capture after animations settle (wait or take 2–3 frames);
6. One observable, binary fact per question;
7. On Wayland, run the `linux-session-health-check` gate first — grim can
   fail when locked/inactive.

## Related Skills

- `linux-capture-injection-probe` — capture channel availability
- `linux-session-health-check` — pre-action session gate
- `astron-rpa-linux-runbook` — Linux limits of `CV.*` and friends

## References

- [Assertion questions and the CV-only path](references/assertion-workflow.md)

## Compatibility

- Read-only real-machine verified on **openKylin 3.0 (huanghe) x86_64 / UKUI
  Wayland (kylin-wlcom)** for the grim-based capture→report chain
  (2026-09-28; see `references/real-machine-verification.md` in the runbook
  skill);
- openKylin 2.0 (x86_64; wlcom Wayland and X11, pending regression;
  ARM64/RISC-V/LoongArch pending regression); other Linux desktops with
  grim or xwd
