---
name: devops-dpkg-build
description: Pre-check, dry-run and build Debian packages with dpkg-buildpackage on openKylin, capture logs, list artifacts and classify build failures. Use when the user wants to build a deb, check a debian/ directory, debug a packaging failure, analyze a build log, or scaffold debian/ for a project.
---

# dpkg Build & Packaging (devops-dpkg-build)

## Description
Automates the Debian packaging workflow on openKylin via `scripts/main.py` (Python 3 stdlib + subprocess):
`check` (debian/ sanity, compat, openKylin `okN` version suffix and series, quilt orig tarball, patches, toolchain, build-deps),
`build --dry-run` (show the command and the `make -n` plan), `build` (run `dpkg-buildpackage -us -uc`, save the log, summarize artifacts, classify 17 common failure types),
`analyze <log>` and `scaffold` (minimal debian/ template, never overwrites).

## Usage Scenarios
"Build ~/src/foo into a deb", "check my debian folder", "dry-run dpkg-buildpackage", "why did this build fail", "scaffold debian/ for this project".

## Workflow
1. `python3 $SKILL_DIR/scripts/main.py check <srcdir>`. Fix ❌ items. Install missing build-deps only after the user agrees (via `linux-apt` or `sudo apt build-dep ./`).
2. `python3 $SKILL_DIR/scripts/main.py build <srcdir> --dry-run`
3. `python3 $SKILL_DIR/scripts/main.py build <srcdir> [--mode binary|any|all|source|full] [--nocheck] [--jobs N] [--lintian]`
4. If it fails, report the first classified cause and the suggested fix, then retry. Use `analyze <log>` for an existing log.
5. Report the result, artifacts (in the parent of srcdir) and the report/log paths (`~/.local/state/openkylin-skills/devops-dpkg-build/`).

## Dependencies
`linux-apt` (toolchain and build-deps); optional `okbs-build-checker`, `community-upstream-patch`.

## Outputs
Build log, `*.report.md` / `*.report.json`, and the build artifacts (.deb/.changes/.buildinfo, plus .dsc etc. for source builds).

## Notes
Always unsigned (`-us -uc`); the skill never handles keys or passwords. Ask the user before any system change or source edit. Exit codes: 0 ok, 1 build failed, 2 pre-check errors, 3 usage error. License: MulanPSL-2.0.
