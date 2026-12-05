#!/usr/bin/env bash
#
# openkylin-skills installer
# ==========================
# One-line installer for openKylin community skills.
# Downloads skills from https://gitee.com/openkylin/openkylin-skills
# and installs them for various AI agent platforms.
#
# Usage:
#   curl -fsSL https://gitee.com/openkylin/openkylin-skills/raw/master/install.sh | bash
#   curl -fsSL ... | bash -s -- --agent openclaw
#   curl -fsSL ... | bash -s -- --agent openclaw --skill ukui-volume
#   curl -fsSL ... | bash -s -- --agent openclaw --category ukui
#   curl -fsSL ... | bash -s -- --list
#
# See --help for full usage.

set -euo pipefail

# Ensure HOME is set (some environments don't have it)
if [[ -z "${HOME:-}" ]]; then
  if [[ -n "${USER:-}" ]]; then
    HOME=$(eval echo ~"$USER" 2>/dev/null || echo /root)
  else
    HOME=/root
  fi
  export HOME
fi
# Fall back to /root when HOME is unusable (e.g. HOME="" left the shell with a
# bogus path); otherwise every mkdir under $HOME fails with EACCES.
if [[ ! -d "$HOME" || ! -w "$HOME" ]]; then
  if [[ -d "/root" && -w "/root" ]]; then
    HOME="/root"
    export HOME
  fi
fi

# ============================================================================
# Constants
# ============================================================================
REPO_OWNER="openkylin"
REPO_NAME="openkylin-skills"
REPO="openkylin/openkylin-skills"
GITEE_API="https://gitee.com/api/v5"
RAW_BASE="https://gitee.com/${REPO}/raw/master"
# CDN host that serves raw files without an API request and without a token.
# /raw/ on gitee.com 302-redirects here; going direct saves a round trip.
RAW_CDN="https://raw.giteeusercontent.com/${REPO}/raw/master"
REPO_WEB="https://gitee.com/${REPO}"
SCRIPT_VERSION="1.2.0"

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
CYAN='\033[0;36m'
BOLD='\033[1m'
DIM='\033[2m'
NC='\033[0m'

# ============================================================================
# Agent platform definitions
# ============================================================================
# Skills are placed as: <base_dir>/<category>/<skill-name>/
# NOTE: the tables are populated in resolve_target_dir() (called after argument
# parsing) because bash expands `${HOME}` at assignment time — building them up
# here would bake in whatever HOME happens to be when the script is sourced.
declare -A AGENT_DIRS
declare -A AGENT_LAYOUT
declare -A AGENT_REQUIRES_FRONTMATTER

# ============================================================================
# Arguments
# ============================================================================
AGENT=""
LAYOUT="nested"
LAYOUT_OVERRIDE=""
SKILL_FILTER=()
CATEGORY_FILTER=""
INSTALL_ALL=false
LIST_ONLY=false
TARGET_DIR=""
DRY_RUN=false
FORCE=false
QUIET=false
STRICT=false
GITEE_TOKEN="${GITEE_TOKEN:-}"
OFFLINE_DIR="${OFFLINE_DIR:-}"

# Statistics (filled by download_skill, printed by do_install)
WARNED_MISSING_FRONTMATTER=()
WARNED_NAME_CONFLICT=()

# ============================================================================
# Utility functions
# ============================================================================
info()  { [[ "$QUIET" == true ]] && return; echo -e "${GREEN}[INFO]${NC}  $*"; }
warn()  { echo -e "${YELLOW}[WARN]${NC}  $*" >&2; }
error() { echo -e "${RED}[ERROR]${NC} $*" >&2; }
debug() { [[ "$DRY_RUN" == true ]] && echo -e "${DIM}[DEBUG]${NC} $*"; }

banner() {
  echo -e "${CYAN}${BOLD}"
  echo "  ╔══════════════════════════════════════════╗"
  printf "  ║   openKylin Skills Installer v%-7s    ║\n" "${SCRIPT_VERSION}"
  echo "  ╚══════════════════════════════════════════╝"
  echo -e "${NC}"
}

# API request with optional token and rate-limit retry
api_get() {
  local url="$1"
  local token_flag=""
  if [[ -n "$GITEE_TOKEN" ]]; then
    token_flag="access_token=${GITEE_TOKEN}"
  fi

  local separator="?"
  [[ "$url" == *"?"* ]] && separator="&"
  local full_url="${url}${separator}${token_flag}"

  local tmpfile
  tmpfile=$(mktemp)
  # NOTE: no -f here — with -f curl drops the body on 4xx and we lose the
  # "Rate Limit Exceeded" message. HTTP status is judged from %{http_code}.
  local http_code
  http_code=$(curl -sSL -w '%{http_code}' -o "$tmpfile" \
    --retry 2 --retry-delay 2 --retry-connrefused \
    "$full_url" 2>/dev/null) || http_code="000"

  if [[ "$http_code" == "403" ]]; then
    error "Gitee API rate limit exceeded."
    if [[ -z "$GITEE_TOKEN" ]]; then
      error "Set GITEE_TOKEN env var to increase rate limit:"
      error "  export GITEE_TOKEN=your_token"
      error "Or get one at: https://gitee.com/personal_access_tokens"
    else
      error "Token leaks too low a quota — try again later or use a token with more scopes."
    fi
    rm -f "$tmpfile"
    return 1
  elif [[ "$http_code" != "200" ]]; then
    local body
    body=$(head -c 200 "$tmpfile" 2>/dev/null | tr -d '\n')
    error "API request failed (HTTP ${http_code}): ${url}"
    [[ -n "$body" ]] && error "  ${body}"
    rm -f "$tmpfile"
    return 1
  fi

  cat "$tmpfile"
  rm -f "$tmpfile"
}

# ============================================================================
# Skill discovery
# ============================================================================

# Normalised skill index: one "category<TAB>group<TAB>skill" line per skill.
#   category = top-level dir under skills/          (ukui, ai, devops, ...)
#   group    = optional sub-category, "" if none    (peony, ...)
#   skill    = directory that actually holds SKILL.md
#
# The repo is NOT uniformly two levels deep: most skills live at
# skills/<category>/<skill>/ but the peony plugins live at
# skills/ukui/peony/<skill>/. A fixed-depth scan silently drops the latter,
# so discovery walks until it finds either a SKILL.md (a skill) or further
# directories (a sub-category).
#
# Served either by the Gitee API (normal) or by scanning a local checkout
# (--offline), so all callers stay backend-agnostic.
PARSER_ROOT="${REPO_ROOT:-skills}"

# Classify a list of repo-relative paths into category/group/skill.
# Input: one file path per line (relative to repo root), e.g.
#   skills/ukui/ukui-volume/SKILL.md
#   skills/ukui/peony/peony-menu-plugin/SKILL.md
#   skills/ukui/peony/peony-menu-plugin/references/foo.md
# Output: "category<US>group<US>skill" per skill. A directory counts as a skill
# iff it contains SKILL.md, which is exactly how WorkBuddy decides too.
parse_skill_paths() {
  python3 -c '
import sys

ROOT = sys.argv[1].strip("/")
US = "\x1f"
skills = {}

for line in sys.stdin:
    path = line.strip()
    if not path.startswith(ROOT + "/"):
        continue
    parts = path.split("/")[len(ROOT.split("/")):]
    # parts: <category>/[<group>/]<skill>/<rest...>
    if parts and parts[-1] == "SKILL.md" and len(parts) >= 3:
        cat = parts[0]
        skill = parts[-2]
        group = parts[1] if len(parts) == 4 else ""
        skills[(cat, group, skill)] = True

for (cat, group, skill) in sorted(skills):
    print(US.join((cat, group, skill)))
' "$PARSER_ROOT"
}

# ---------------------------------------------------------------------------
# Skill index, three backends in order of preference (see skill_index):
#   1. /git/trees?recursive=1   — one request, cheapest, but Gitee answers
#      anonymous callers with 403 "Rate Limit Exceeded" (this is a policy-level
#      block, not a per-minute quota: it persists for anonymous traffic).
#   2. repo archive (zip)       — no API, no token, works anonymously.
#   3. GITEE_TOKEN              — only needed if the above two are unavailable.
# ---------------------------------------------------------------------------
# The zip path lives here and the file's existence IS the mode flag: skill_index
# runs inside $(...), so anything it sets itself is lost on return. The main
# shell prepares the archive up front (prepare_archive_fallback), and every
# later phase just checks whether the file is there.
ARCHIVE_ZIP=""

# Read archive members and print "category<US>group<US>skill" using the same
# depth rule as parse_skill_paths. Pure python zipfile: no unzip dependency,
# UTF-8 names survive, and nothing is written to disk to build the index.
index_from_archive() {
  local zip="$1"
  python3 - "$zip" "$PARSER_ROOT" <<'PY'
import sys, zipfile

archive, root = sys.argv[1], sys.argv[2].strip("/")
prefix = None
paths = []
with zipfile.ZipFile(archive) as zf:
    for name in zf.namelist():
        if prefix is None and "/" in name:
            prefix = name.split("/", 1)[0] + "/"
        if name.startswith((prefix or "") + root + "/") and not name.endswith("/"):
            paths.append(name[len(prefix or ""):])

US = "\x1f"
skills = {}
for path in paths:
    parts = path.split("/")[len(root.split("/")):]
    if parts and parts[-1] == "SKILL.md" and len(parts) >= 3:
        skills[(parts[0], parts[1] if len(parts) == 4 else "", parts[-2])] = True

for key in sorted(skills):
    print(US.join(key))
PY
}

# Download the branch archive once; returns 0 and leaves the zip in ARCHIVE_ZIP
fetch_archive() {
  [[ -n "${ARCHIVE_ZIP:-}" && -s "$ARCHIVE_ZIP" ]] && return 0
  ARCHIVE_ZIP=$(mktemp "${TMPDIR:-/tmp}/openkylin-skills-XXXXXX.zip") || return 1
  if ! curl -fsSL --max-time 180 --retry 2 --retry-delay 2 \
      "${REPO_WEB}/repository/archive/master.zip" -o "$ARCHIVE_ZIP" 2>/dev/null \
     || [[ ! -s "$ARCHIVE_ZIP" ]]; then
    rm -f "$ARCHIVE_ZIP"; ARCHIVE_ZIP=""
    return 1
  fi
  [[ -s "$ARCHIVE_ZIP" ]] || { rm -f "$ARCHIVE_ZIP"; ARCHIVE_ZIP=""; return 1; }
  return 0
}

skill_index() {
  if [[ -n "$OFFLINE_DIR" ]]; then
    # Local checkout: list SKILL.md files as repo-relative paths
    local root="${OFFLINE_DIR}/skills" d
    local base_len=$(( ${#OFFLINE_DIR} + 1 ))
    find "$root" -mindepth 3 -maxdepth 4 -name SKILL.md 2>/dev/null \
      | sed "s|^${OFFLINE_DIR}/||" \
      | PARSER_ROOT="skills" parse_skill_paths
    return 0
  fi

  # Online: one /git/trees?recursive=1 request instead of one per directory.
  # NB: under `set -e` an `if json=$(cmd)` that fails would abort before we can
  # fall back, so capture the status separately.
  local json rc=0
  json=$(api_get "${GITEE_API}/repos/${REPO}/git/trees/master?recursive=1") || rc=$?
  if [[ $rc -eq 0 && -n "$json" ]]; then
    # truncated=1 means Gitee cut the listing; fall back to a loud warning
    if printf '%s' "$json" | grep -q '"truncated":true'; then
      warn "Repository tree was truncated by the API — skill list may be incomplete."
    fi
    printf '%s' "$json" | python3 -c '
import json, sys
data = json.load(sys.stdin)
for item in data.get("tree", []):
    if item.get("type") == "blob":
        print(item["path"])
' | PARSER_ROOT="skills" parse_skill_paths
    return 0
  fi

  # API refused (commonly 403 for anonymous callers) — use the archive instead.
  # skill_index always runs inside $(...), so it cannot hand the zip path back
  # to the caller; prepare_archive_fallback() prepares it in the main shell.
  local arc_rc=0
  fetch_archive || arc_rc=$?
  if [[ $arc_rc -eq 0 && -s "${ARCHIVE_ZIP:-}" ]]; then
    info "Gitee API unavailable — falling back to the repository archive." >&2
    # index_from_archive already emits "cat<US>group<US>skill" (it classifies
    # paths internally), so it must NOT be piped into parse_skill_paths again.
    index_from_archive "$ARCHIVE_ZIP"
    return 0
  fi
  return 1
}

# Pre-download the archive into the *caller's* shell when the API is unusable,
# so the download phase extracts members locally instead of calling an API that
# just answered 403. Must be invoked outside $(...).
prepare_archive_fallback() {
  [[ -n "$OFFLINE_DIR" ]] && return 0
  [[ -n "${ARCHIVE_ZIP:-}" && -s "$ARCHIVE_ZIP" ]] && return 0
  api_get "${GITEE_API}/repos/${REPO}/git/trees/master?recursive=1" >/dev/null 2>&1 \
    && return 0
  if fetch_archive; then
    info "Using the repository archive (bypasses Gitee API quota)."
  fi
  return 0
}

# ============================================================================
# Skill download (recursive)
# ============================================================================

# Download a single file from raw URL
download_file() {
  local remote_path="$1"
  local local_path="$2"

  if [[ "$DRY_RUN" == true ]]; then
    echo "  ${DIM}[dry-run]${NC} download ${remote_path} -> ${local_path}"
    return 0
  fi

  local dir
  dir=$(dirname "$local_path")
  mkdir -p "$dir"

  if [[ -n "$OFFLINE_DIR" ]]; then
    cp -a "${OFFLINE_DIR}/${remote_path}" "$local_path" 2>/dev/null || {
      warn "Failed to copy: ${remote_path}"
      return 1
    }
    return 0
  fi

  # Archive mode: pull the single member out of the already-downloaded zip
  # instead of hitting raw for every file (avoids 429s on large skills).
  if [[ -n "${ARCHIVE_ZIP:-}" && -s "$ARCHIVE_ZIP" ]]; then
    python3 - "$ARCHIVE_ZIP" "$remote_path" "$local_path" <<'PY' 2>/dev/null && return 0
import sys, zipfile
archive, member_path, dest = sys.argv[1:4]
with zipfile.ZipFile(archive) as zf:
    prefix = zf.namelist()[0].split("/", 1)[0] + "/"
    with zf.open(prefix + member_path) as src, open(dest, "wb") as dst:
        dst.write(src.read())
PY
    warn "Failed to extract: ${remote_path}"
    return 1
  fi

  # CDN first (no redirect, no API quota), then the /raw/ endpoint as fallback.
  curl -fsSL --retry 3 --retry-delay 1 "${RAW_CDN}/${remote_path}" -o "$local_path" 2>/dev/null \
    || curl -fsSL --retry 3 --retry-delay 1 "${RAW_BASE}/${remote_path}" -o "$local_path" 2>/dev/null \
    || {
    warn "Failed to download: ${remote_path}"
    return 1
  }
  return 0
}

# Recursively list all files in a repo directory via API
list_files_recursive() {
  local path="$1"
  local json
  json=$(api_get "${GITEE_API}/repos/${REPO}/contents/${path}") || return 1
  echo "$json" | python3 -c "
import json, sys

def walk(items, prefix):
    for item in items:
        relpath = prefix + '/' + item['name'] if prefix else item['name']
        if item['type'] == 'file':
            print(relpath)
        elif item['type'] == 'dir':
            # recurse via marker (caller handles)
            print('DIR:' + relpath)

data = json.load(sys.stdin)
walk(data, '${path}')
"
}

# Download a skill directory
# Usage: download_skill <category> <skill> <target_base> [group]
#   group is the optional sub-category (e.g. "peony" in skills/ukui/peony/<skill>)
download_skill() {
  local category="$1"
  local skill_name="$2"
  local target_base="$3"
  local group="${4:-}"

  local skill_path="skills/${category}/${skill_name}"
  [[ -n "$group" ]] && skill_path="skills/${category}/${group}/${skill_name}"

  # Human-readable id used in log lines and nested target paths
  local skill_id="$skill_name"
  [[ -n "$group" ]] && skill_id="${group}/${skill_name}"

  if [[ "$DRY_RUN" == true ]]; then
    local preview_target
    if [[ "$LAYOUT" == "flat" ]]; then
      local dn
      dn=$(declared_skill_name "${OFFLINE_DIR:-.}/${skill_path}/SKILL.md" 2>/dev/null || true)
      preview_target="${target_base}/${dn:-$skill_name}"
    else
      preview_target="${target_base}/${category}/${skill_id}"
    fi
    info "[dry-run] Would install: ${category}/${skill_id} -> ${preview_target}"
    return 0
  fi

  # Stage into a temp dir first so we can normalise (frontmatter injection,
  # meta files) before copying to the final location.
  local staging
  staging=$(mktemp -d)
  # shellcheck disable=SC2064
  trap "rm -rf '${staging}'" RETURN

  # ---- Offline: straight copy from a local checkout ------------------------
  if [[ -n "$OFFLINE_DIR" ]]; then
    local src="${OFFLINE_DIR}/${skill_path}"
    if [[ ! -d "$src" ]]; then
      warn "Not found in offline checkout: ${skill_path}"
      echo -e "  ${RED}✗${NC} ${category}/${skill_id} (missing)"
      return 1
    fi
    cp -a "$src/." "$staging/" 2>/dev/null || {
      warn "Failed to copy from local checkout: ${src}"
      echo -e "  ${RED}✗${NC} ${category}/${skill_id} (copy failed)"
      return 1
    }
    local total_files=0
    total_files=$(find "$staging" -type f | wc -l)
    local failed_files=0
    place_skill "$staging" "$skill_name" "$category" "$target_base" "$total_files" "$failed_files" "$skill_id"
    return $?
  fi

  # ---- Archive mode: unpack the whole skill dir in one shot -----------------
  if [[ -n "${ARCHIVE_ZIP:-}" && -s "$ARCHIVE_ZIP" ]]; then
    local extracted
    extracted=$(python3 - "$ARCHIVE_ZIP" "$skill_path" "$staging" <<'PY'
import os, sys, zipfile
archive, skill_path, dest = sys.argv[1:4]
count = 0
with zipfile.ZipFile(archive) as zf:
    prefix = zf.namelist()[0].split("/", 1)[0] + "/" + skill_path + "/"
    for name in zf.namelist():
        if not name.startswith(prefix) or name.endswith("/"):
            continue
        rel = name[len(prefix):]
        target = os.path.join(dest, rel)
        os.makedirs(os.path.dirname(target), exist_ok=True)
        with zf.open(name) as src, open(target, "wb") as out:
            out.write(src.read())
        count += 1
print(count)
PY
) || extracted=0
    if [[ "${extracted:-0}" -eq 0 ]]; then
      warn "Not found in repository archive: ${skill_path}"
      echo -e "  ${RED}✗${NC} ${category}/${skill_id} (missing)"
      return 1
    fi
    place_skill "$staging" "$skill_name" "$category" "$target_base" "$extracted" "0" "$skill_id"
    return $?
  fi

  # Use a queue-based BFS to avoid deep recursion
  local -a dirs_to_visit=("$skill_path")
  local total_files=0
  local failed_files=0

  while [[ ${#dirs_to_visit[@]} -gt 0 ]]; do
    local current="${dirs_to_visit[0]}"
    dirs_to_visit=("${dirs_to_visit[@]:1}")

    local entries
    entries=$(api_get "${GITEE_API}/repos/${REPO}/contents/${current}") || {
      warn "Failed to list: ${current}"
      continue
    }

    # Parse entries
    local parsed
    parsed=$(echo "$entries" | python3 -c "
import json, sys
data = json.load(sys.stdin)
for item in data:
    prefix = 'FILE' if item['type'] == 'file' else 'DIR'
    print(f\"{prefix}:{item['path']}\")
" 2>/dev/null) || continue

    while IFS= read -r line; do
      [[ -z "$line" ]] && continue
      local type="${line%%:*}"
      local fpath="${line#*:}"

      if [[ "$type" == "FILE" ]]; then
        # Compute relative path from skill_path
        local relpath="${fpath#${skill_path}/}"
        download_file "$fpath" "${staging}/${relpath}" && {
          total_files=$((total_files + 1))
        } || {
          failed_files=$((failed_files + 1))
        }
      elif [[ "$type" == "DIR" ]]; then
        dirs_to_visit+=("$fpath")
      fi
    done <<< "$parsed"
  done

  place_skill "$staging" "$skill_name" "$category" "$target_base" "$total_files" "$failed_files" "$skill_id"
  return $?
}

# Normalise a staged skill and move it to its final location.
# Args: staging_dir skill_name category target_base total_files failed_files [skill_id]
#   skill_id = display id / nested sub-path ("peony/<skill>"), defaults to skill_name
place_skill() {
  local staging="$1"
  local skill_name="$2"
  local category="$3"
  local target_base="$4"
  local total_files="$5"
  local failed_files="$6"
  local skill_id="${7:-$2}"

  # Nothing landed on disk — report and bail out
  if [[ ! -d "$staging" || -z "$(ls -A "$staging" 2>/dev/null)" ]]; then
    if [[ $failed_files -gt 0 ]]; then
      echo -e "  ${YELLOW}⚠${NC} ${category}/${skill_id} (partial: ${failed_files} files failed)"
    else
      echo -e "  ${RED}✗${NC} ${category}/${skill_id} (no files downloaded)"
    fi
    return 1
  fi

  # ---- Platform-specific normalisation -------------------------------------
  if [[ -n "$AGENT" && "${AGENT_REQUIRES_FRONTMATTER[$AGENT]:-}" == "true" ]]; then
    normalise_frontmatter "$staging" "$skill_name" "$category" || failed_files=$((failed_files + 1))
    # Remove skills-repo specific meta files from the installed copy
    rm -f "${staging}/SKILL.en.md" "${staging}/.skill-meta.json"
  fi

  # ---- Move into place -----------------------------------------------------
  # The destination directory is named after SKILL.md's `name:` field when the
  # two differ, otherwise WorkBuddy shows a folder name that has nothing to do
  # with what the skill registers itself as.
  local install_name
  install_name=$(declared_skill_name "${staging}/SKILL.md" 2>/dev/null || true)
  [[ -z "$install_name" ]] && install_name="$skill_name"

  local target_path
  if [[ "$LAYOUT" == "flat" ]]; then
    target_path="${target_base}/${install_name}"
    if [[ -e "$target_path" && "$FORCE" != true ]]; then
      warn "Skill already exists, overwriting: ${target_path}"
    fi
  else
    target_path="${target_base}/${category}/${skill_id}"
  fi

  rm -rf "$target_path"
  mkdir -p "$(dirname "$target_path")"
  cp -a "$staging/." "$target_path/" 2>/dev/null || {
    warn "Failed to copy into: ${target_path}"
    echo -e "  ${RED}✗${NC} ${category}/${skill_id} (copy failed)"
    return 1
  }

  if [[ $failed_files -gt 0 ]]; then
    echo -e "  ${YELLOW}⚠${NC} ${category}/${skill_id} (partial: ${failed_files} files failed)"
    return 0
  fi
  echo -e "  ${GREEN}✓${NC} ${category}/${skill_id} (${total_files} files)"
  return 0
}

# ----------------------------------------------------------------------------
# WorkBuddy frontmatter normalisation
# ----------------------------------------------------------------------------
# Read the `name:` value out of a SKILL.md frontmatter (best effort, no deps).
declared_skill_name() {
  local md="$1"
  [[ -f "$md" ]] || return 1
  python3 - "$md" <<'PY'
import re
import sys

text = open(sys.argv[1], encoding="utf-8").read()
m = re.match(r"\A---\r?\n(.*?)\r?\n---[ \t]*\r?\n", text, re.S)
if not m:
    sys.exit(1)
n = re.search(r"^name[ \t]*:[ \t]*(.+?)[ \t]*$", m.group(1), re.M)
if not n:
    sys.exit(1)
value = n.group(1).strip().strip('"').strip("'")
if not value:
    sys.exit(1)
print(value)
PY
}

# WorkBuddy reads `name` + `description` from SKILL.md YAML frontmatter.
# 17 of the skills in this repo ship without frontmatter (plain "# 标题" +
# "## 技能描述" markdown), which makes them invisible to WorkBuddy.
# Here we synthesise the missing frontmatter from the existing headings.
#
# Returns 0 on success (file usable), 1 on hard failure (only when --strict).
normalise_frontmatter() {
  local dir="$1"
  local skill_name="$2"
  local category="$3"
  local skill_md="${dir}/SKILL.md"

  if [[ ! -f "$skill_md" ]]; then
    warn "SKILL.md missing in ${category}/${skill_name}"
    [[ "$STRICT" == true ]] && return 1
    return 0
  fi

  local rc=0
  local action
  action=$(python3 - "$skill_md" "$skill_name" <<'PY'
import re
import sys

path, fallback_name = sys.argv[1], sys.argv[2]

with open(path, encoding="utf-8") as fh:
    text = fh.read()

FM_RE = re.compile(r"\A---\r?\n(.*?)\r?\n---[ \t]*\r?\n?", re.S)
H1_RE = re.compile(r"^#[ \t]+(.+?)[ \t]*$", re.M)
DESC_SEC_RE = re.compile(
    r"^##+[ \t]*(?:技能描述|描述|Skill Description|Description|简介|概述|功能简介)[ \t]*$",
    re.M | re.I,
)
SECTION_RE = re.compile(r"^#{1,6}[ \t]", re.M)


def _describe(body, fallback):
    sec = DESC_SEC_RE.search(body)
    if sec:
        rest = body[sec.end():]
        nxt = SECTION_RE.search(rest)
        block = rest[: nxt.start()] if nxt else rest
    else:
        h1 = H1_RE.search(body)
        block = body[h1.end():] if h1 else body[:800]
    lines = [ln.strip() for ln in block.strip().splitlines()]
    lines = [ln.lstrip("-*> ").strip() for ln in lines if ln.strip()]
    if not lines:
        return fallback
    return " ".join(lines)[:500]


m = FM_RE.match(text)
if m:
    fm = m.group(1)
    body = text[m.end():]
    have_name = re.search(r"^name[ \t]*:", fm, re.M)
    have_desc = re.search(r"^description[ \t]*:", fm, re.M)
    if have_name and have_desc:
        print("")
        sys.exit(0)
    # Frontmatter exists but is incomplete — append only the missing keys
    additions = []
    if not have_name:
        additions.append(f"name: {fallback_name}")
    if not have_desc:
        desc = _describe(body, fallback_name)
        additions.append("description: >-\n  " + desc.replace("\n", " "))
    new_fm = fm.rstrip("\n") + "\n" + "\n".join(additions)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(f"---\n{new_fm}\n---\n{body.lstrip(chr(10))}")
    print("PATCHED")
    sys.exit(0)

# No frontmatter at all: build one from H1 + description section.
h1 = H1_RE.search(text)
desc = _describe(text[h1.end():] if h1 else text, fallback_name)
front = f"---\nname: {fallback_name}\ndescription: >-\n  {desc}\n---\n"
with open(path, "w", encoding="utf-8") as fh:
    fh.write(front + text)
print("ADDED")
PY
)
  rc=$?

  if [[ $rc -ne 0 ]]; then
    warn "Could not generate frontmatter for ${category}/${skill_name}"
    [[ "$STRICT" == true ]] && return 1
    return 0
  fi

  [[ "$action" == "ADDED" || "$action" == "PATCHED" ]] && WARNED_MISSING_FRONTMATTER+=("${category}/${skill_name}")
  return 0
}

# ============================================================================
# Display functions
# ============================================================================

print_skill_list() {
  banner
  echo -e "${BOLD}Available skills:${NC}"
  echo ""

  local rows
  rows=$(skill_index) || { error "Failed to list skills"; return 1; }

  local prev_cat="" prev_group="" cat group skill
  while IFS=$'\x1f' read -r cat group skill; do
    [[ -z "$cat" || -z "$skill" ]] && continue
    if [[ "$cat" != "$prev_cat" ]]; then
      echo -e "  ${BLUE}${BOLD}[${cat}]${NC}"
      prev_cat="$cat"; prev_group=""
    fi
    if [[ -n "$group" && "$group" != "$prev_group" ]]; then
      echo -e "    ${DIM}${group}/${NC}"
      prev_group="$group"
    elif [[ -z "$group" ]]; then
      prev_group=""
    fi
    if [[ -n "$group" ]]; then
      echo -e "      • ${skill}"
    else
      echo -e "    • ${skill}"
    fi
  done <<< "$rows"
  echo ""

  echo -e "${DIM}Install examples:${NC}"
  echo -e "  ${CYAN}# Install all skills for openclaw${NC}"
  echo -e "  curl -fsSL ${RAW_BASE}/install.sh | bash -s -- --agent openclaw"
  echo ""
  echo -e "  ${CYAN}# Install specific skill${NC}"
  echo -e "  curl -fsSL ${RAW_BASE}/install.sh | bash -s -- --agent openclaw --skill ukui-volume"
  echo ""
  echo -e "  ${CYAN}# Install a whole category${NC}"
  echo -e "  curl -fsSL ${RAW_BASE}/install.sh | bash -s -- --agent openclaw --category ukui"
}

# ============================================================================
# Argument parsing
# ============================================================================
show_help() {
  banner
  cat <<'HELP'
Usage:
  install.sh [OPTIONS]

Options:
  --agent <name>        Target agent platform
                        (openclaw | kylin-bot | claw | workbuddy | workbuddy-project)
                        Determines where skills are installed.
                        Can also be set via AGENT_TARGET env var
                        (AGENT env var is honoured too, but it is normally
                        already taken by the shell — prefer AGENT_TARGET).

  --skill <name>        Install specific skill(s). Comma-separated for multiple.
                        Example: --skill ukui-volume,ukui-wifi

  --category <name>     Install all skills in a category.
                        Categories: ukui, community, devops, ai, domain, linux-generic

  --all                 Install all skills (default if no --skill or --category given)

  --target <path>       Custom installation directory (overrides --agent default)

  --layout <mode>       Directory layout: nested (<category>/<name>/) or flat (<name>/).
                        Defaults to each agent's convention (kylin-bot and workbuddy
                        default to flat; openclaw and claw default to nested)

  --list                List all available skills without installing

  --offline <path>      Install from a local clone instead of the Gitee API
                        (no network, no rate limit). Useful for CI and for
                        testing the installer itself.

  --dry-run             Show what would be done without actually downloading

  --force               Overwrite existing skills without asking

  --strict              Fail a skill when its SKILL.md cannot be normalised
                        (default: warn and continue)

  --quiet               Suppress info messages

  -h, --help            Show this help message

Environment:
  GITEE_TOKEN           Gitee personal access token for higher API rate limits
                        Get one at: https://gitee.com/personal_access_tokens
  AGENT_TARGET          Same as --agent (env fallback)
  OFFLINE_DIR           Same as --offline (env fallback)

Agent platforms:
  openclaw              Skills installed to ~/.openclaw/skills/<category>/<name>/
  kylin-bot             Skills installed to ~/.kylinbot/workspace/skills/<category>/<name>/
  claw                  Skills installed to ~/.claw/skills/<category>/<name>/
  workbuddy             Skills installed to ~/.workbuddy/skills/<name>/  (user-level)
  workbuddy-project     Skills installed to ./.workbuddy/skills/<name>/ (current project)
  (custom)              Use --target to specify a custom path

WorkBuddy notes:
  WorkBuddy resolves a skill by the `name:` field in SKILL.md frontmatter and
  ignores directories without a valid SKILL.md, so workbuddy targets use a
  flat layout (<base>/<name>/) and the installer auto-generates missing
  frontmatter (name + description) from the existing "## 技能描述" section.
  Installed user-level skills are picked up after restarting WorkBuddy.

Examples:
  # Interactive install (prompts for agent if not specified)
  curl -fsSL https://gitee.com/openkylin/openkylin-skills/raw/master/install.sh | bash

  # Install all UKUI skills for openclaw
  curl -fsSL ... | bash -s -- --agent openclaw --category ukui

  # Install specific skills
  curl -fsSL ... | bash -s -- --agent openclaw --skill ukui-volume,ukui-wifi

  # Install everything to WorkBuddy (user-level)
  curl -fsSL ... | bash -s -- --agent workbuddy --all

  # Install a couple of skills into the current project's .workbuddy/skills
  curl -fsSL ... | bash -s -- --agent workbuddy-project --skill ukui-volume

  # Install everything to a custom location
  curl -fsSL ... | bash -s -- --target /opt/my-agent/skills --all

  # List available skills
  curl -fsSL ... | bash -s -- --list
HELP
}

parse_args() {
  # Support both direct args and piped args (bash -s -- ...)
  while [[ $# -gt 0 ]]; do
    case "$1" in
      --agent)
        AGENT="$2"; shift 2 ;;
      --skill)
        IFS=',' read -ra SKILL_FILTER <<< "$2"; shift 2 ;;
      --category)
        CATEGORY_FILTER="$2"; shift 2 ;;
      --all)
        INSTALL_ALL=true; shift ;;
      --target)
        TARGET_DIR="$2"; shift 2 ;;
      --layout)
        LAYOUT_OVERRIDE="${2:-}"; shift
        if [[ "$LAYOUT_OVERRIDE" != "nested" && "$LAYOUT_OVERRIDE" != "flat" ]]; then
          error "--layout must be 'nested' or 'flat' (got: '${LAYOUT_OVERRIDE}')"
          exit 1
        fi
        shift ;;
      --offline)
        OFFLINE_DIR="${2:-}"; shift
        if [[ -z "$OFFLINE_DIR" ]]; then
          error "--offline needs a path to a local checkout of ${REPO}"
          exit 1
        fi
        [[ -d "$OFFLINE_DIR/skills" ]] || {
          error "Not a skills checkout (missing skills/): ${OFFLINE_DIR}"
          exit 1
        }
        OFFLINE_DIR="$(cd "$OFFLINE_DIR" && pwd)"
        shift ;;
      --list)
        LIST_ONLY=true; shift ;;
      --dry-run)
        DRY_RUN=true; shift ;;
      --force)
        FORCE=true; shift ;;
      --strict)
        STRICT=true; shift ;;
      --quiet)
        QUIET=true; shift ;;
      -h|--help)
        show_help; exit 0 ;;
      *)
        error "Unknown option: $1"
        echo "Run with --help for usage."
        exit 1 ;;
    esac
  done

  # Env var fallback for agent
  # NOTE: AGENT_TARGET first; AGENT is usually exported by the shell/agent env
  # and would otherwise silently hijack an unrelated value.
  if [[ -z "$AGENT" && -n "${AGENT_TARGET:-}" ]]; then
    AGENT="$AGENT_TARGET"
  fi
  if [[ -z "$AGENT" && -n "${AGENT_TYPE:-}" ]]; then
    AGENT="$AGENT_TYPE"
  fi
}

# ============================================================================
# Interactive prompt
# ============================================================================
prompt_agent() {
  if [[ -n "$AGENT" || -n "$TARGET_DIR" ]]; then
    return
  fi

  # If stdin is a terminal, prompt interactively
  if [[ -t 0 ]]; then
    echo -e "${BOLD}Select target agent platform:${NC}"
    echo "  1) openclaw    (OpenClaw Agent, ~/.openclaw/skills/)"
    echo "  2) kylin-bot   (Kylin Bot, ~/.kylinbot/workspace/skills/)"
    echo "  3) claw        (Claw Agent, ~/.claw/skills/)"
    echo "  4) workbuddy   (WorkBuddy, ~/.workbuddy/skills/)"
    echo "  5) workbuddy-project (WorkBuddy, ./.workbuddy/skills/ of current dir)"
    echo "  6) custom      (Specify directory)"
    echo ""
    read -rp "Choice [1-6]: " choice
    case "$choice" in
      1) AGENT="openclaw" ;;
      2) AGENT="kylin-bot" ;;
      3) AGENT="claw" ;;
      4) AGENT="workbuddy" ;;
      5) AGENT="workbuddy-project" ;;
      6)
        read -rp "Enter target directory: " TARGET_DIR
        ;;
      *)
        error "Invalid choice"
        exit 1
        ;;
    esac
  else
    # Non-interactive: require explicit agent or target
    error "No agent specified. Use --agent <name> or --target <path>."
    echo "Run with --help for usage."
    exit 1
  fi
}

# ============================================================================
# Resolve target directory
# ============================================================================
resolve_target_dir() {
  # ---- Platform tables ------------------------------------------------------
  # openclaw / claw use a nested layout: <base>/<category>/<name>/
  #   -> keeps categories apart, no skill-name collisions across categories.
  # kylin-bot / workbuddy / workbuddy-project use a flat layout: <base>/<name>/
  #   -> KylinBot 0.7.5 scans top-level workspace skill directories, and WorkBuddy
  #      resolves skills by SKILL.md frontmatter `name:`, so flat is the safest shape.
  AGENT_DIRS=(
    ["openclaw"]="${HOME}/.openclaw/skills"
    ["kylin-bot"]="${HOME}/.kylinbot/workspace/skills"
    ["claw"]="${HOME}/.claw/skills"
    ["workbuddy"]="${HOME}/.workbuddy/skills"
    ["workbuddy-project"]="${PWD}/.workbuddy/skills"
  )
  AGENT_LAYOUT=(
    ["openclaw"]="nested"
    ["kylin-bot"]="flat"
    ["claw"]="nested"
    ["workbuddy"]="flat"
    ["workbuddy-project"]="flat"
  )
  # WorkBuddy ignores a skill whose SKILL.md lacks `name` / `description`.
  AGENT_REQUIRES_FRONTMATTER=(
    ["workbuddy"]="true"
    ["workbuddy-project"]="true"
  )

  # Layout defaults to nested (openclaw / kylin-bot / claw convention)
  LAYOUT="nested"

  if [[ -n "$TARGET_DIR" ]]; then
    mkdir -p "$TARGET_DIR"
  elif [[ -n "$AGENT" ]]; then
    if [[ -v "AGENT_DIRS[$AGENT]" ]]; then
      TARGET_DIR="${AGENT_DIRS[$AGENT]}"
      mkdir -p "$TARGET_DIR"
    else
      # Unknown agent: use ~/.<agent>/skills as convention
      TARGET_DIR="${HOME}/.${AGENT}/skills"
      warn "Unknown agent '${AGENT}', using default path: ${TARGET_DIR}"
      mkdir -p "$TARGET_DIR"
    fi
  else
    error "Cannot determine target directory. Use --agent or --target."
    exit 1
  fi

  # Per-agent install layout (can be overridden via --layout)
  if [[ -n "$AGENT" && -v "AGENT_LAYOUT[$AGENT]" ]]; then
    LAYOUT="${AGENT_LAYOUT[$AGENT]}"
  fi
  if [[ -n "$LAYOUT_OVERRIDE" ]]; then
    LAYOUT="$LAYOUT_OVERRIDE"
  fi

  # --category is only meaningful for the nested layout
  if [[ -n "$CATEGORY_FILTER" && "$LAYOUT" == "flat" ]]; then
    warn "'${AGENT:-custom}' uses a flat layout — --category is ignored, all skills in '${CATEGORY_FILTER}' will be installed side by side."
  fi
}

# ============================================================================
# Main install logic
# ============================================================================
do_install() {
  local target="$1"
  local installed=0
  local failed=0
  local total=0

  # If the API is blocked for this caller, grab the archive once now — inside
  # this shell, so the download phase can actually see ARCHIVE_ZIP.
  prepare_archive_fallback

  # Case 1: specific skills
  if [[ ${#SKILL_FILTER[@]} -gt 0 ]]; then
    # Resolve all skills once (1 request per category, not per skill)
    local all_skills
    if ! all_skills=$(skill_index 2>/dev/null); then
      error "Failed to list skills from ${REPO}."
      error "Gitee refused the API request and the repository archive could not be fetched."
      error "Retry later, or supply a token:  GITEE_TOKEN=xxx bash install.sh ..."
      exit 1
    fi
    if [[ -z "$all_skills" ]]; then
      error "Skill index is empty — refusing to guess. Please report this."
      exit 1
    fi

    for skill_name in "${SKILL_FILTER[@]}"; do
      local found=false
      # Accept "skill", "group/skill", "category/skill" or "category/group/skill".
      # A two-part form is disambiguated against the real category list, so
      # "peony/foo" is read as group/skill while "ukui/foo" is category/skill.
      local want_cat="" want_group="" want_name="$skill_name"
      if [[ "$skill_name" == */* ]]; then
        local first="${skill_name%%/*}" part_rest="${skill_name#*/}"
        if [[ "$part_rest" == */* ]]; then
          want_cat="$first"
          want_group="${part_rest%%/*}"
          want_name="${part_rest#*/}"
        elif printf '%s\n' "$all_skills" | cut -d$'\x1f' -f1 | grep -qxF "$first"; then
          want_cat="$first"
          want_name="$part_rest"
        else
          want_group="$first"
          want_name="$part_rest"
        fi
      fi

      while IFS=$'\x1f' read -r cat group name; do
        [[ -z "$cat" || -z "$name" ]] && continue
        [[ "$name" == "$want_name" ]] || continue
        [[ -n "$want_cat" && "$cat" != "$want_cat" ]] && continue
        [[ -n "$want_group" && "$group" != "$want_group" ]] && continue
        total=$((total + 1))
        download_skill "$cat" "$name" "$target" "$group" && installed=$((installed + 1)) || failed=$((failed + 1))
        found=true
        break
      done <<< "$all_skills"

      if [[ "$found" == false ]]; then
        warn "Skill not found: ${skill_name}"
        failed=$((failed + 1))
      fi
    done

  # Case 2: specific category
  elif [[ -n "$CATEGORY_FILTER" ]]; then
    local rows
    if ! rows=$(skill_index 2>/dev/null); then
      error "Failed to list skills from ${REPO} (API refused and archive unavailable)."
      exit 1
    fi
    rows=$(printf '%s\n' "$rows" | awk -v c="$CATEGORY_FILTER" -F'\x1f' '$1==c')
    if [[ -z "$rows" ]]; then
      error "Category not found (or empty): ${CATEGORY_FILTER}"
      exit 1
    fi
    while IFS=$'\x1f' read -r cat group skill_name; do
      [[ -z "$skill_name" ]] && continue
      total=$((total + 1))
      download_skill "$cat" "$skill_name" "$target" "$group" && installed=$((installed + 1)) || failed=$((failed + 1))
    done <<< "$rows"

  # Case 3: all skills
  else
    local rows
    rows=$(skill_index) || { error "Failed to list skills"; exit 1; }
    while IFS=$'\x1f' read -r cat group skill_name; do
      [[ -z "$cat" || -z "$skill_name" ]] && continue
      total=$((total + 1))
      download_skill "$cat" "$skill_name" "$target" "$group" && installed=$((installed + 1)) || failed=$((failed + 1))
    done <<< "$rows"
  fi

  # Summary
  echo ""
  if [[ "$DRY_RUN" == true ]]; then
    echo -e "${BOLD}[DRY RUN]${NC} Would install ${total} skill(s)"
  else
    echo -e "${BOLD}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
    if [[ $failed -eq 0 ]]; then
      echo -e "${GREEN}${BOLD}✓ Done!${NC} Installed ${installed} skill(s) to ${target}"
    else
      echo -e "${YELLOW}${BOLD}⚠ Partial:${NC} ${installed} succeeded, ${failed} failed → ${target}"
    fi
    echo -e "${BOLD}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"

    # WorkBuddy-specific post-install notes
    if [[ -n "$AGENT" && "${AGENT_REQUIRES_FRONTMATTER[$AGENT]:-}" == "true" ]]; then
      if [[ ${#WARNED_MISSING_FRONTMATTER[@]} -gt 0 ]]; then
        echo ""
        info "Frontmatter auto-generated (SKILL.md had none) for ${#WARNED_MISSING_FRONTMATTER[@]} skill(s):"
        echo -e "  ${DIM}${WARNED_MISSING_FRONTMATTER[*]}${NC}"
        warn "Please review the generated 'description' fields — they are derived from the"
        warn "existing '技能描述' section and truncated to 500 characters."
      fi
      echo ""
      info "Restart WorkBuddy (or reload the window) to pick up user-level skills."
      echo -e "  ${DIM}Installed path: ${target}${NC}"
    fi
  fi
}

# ============================================================================
# Main
# ============================================================================
main() {
  # The archive (archive-fallback mode) is one temp file for the whole run
  trap '[[ -n "${ARCHIVE_ZIP:-}" ]] && rm -f "$ARCHIVE_ZIP"' EXIT

  parse_args "$@"

  # --help
  if [[ "$LIST_ONLY" == true ]]; then
    print_skill_list
    exit 0
  fi

  # Determine target
  prompt_agent
  resolve_target_dir

  banner
  echo -e "  Agent:    ${BOLD}${AGENT:-custom}${NC}"
  echo -e "  Layout:   ${BOLD}${LAYOUT}${NC}"
  echo -e "  Target:   ${BOLD}${TARGET_DIR}${NC}"
  if [[ ${#SKILL_FILTER[@]} -gt 0 ]]; then
    echo -e "  Skills:   ${BOLD}${SKILL_FILTER[*]}${NC}"
  elif [[ -n "$CATEGORY_FILTER" ]]; then
    echo -e "  Category: ${BOLD}${CATEGORY_FILTER}${NC}"
  else
    echo -e "  Scope:    ${BOLD}all skills${NC}"
  fi
  echo ""

  do_install "$TARGET_DIR"
}

main "$@"
