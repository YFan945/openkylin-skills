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

# ============================================================================
# Constants
# ============================================================================
REPO_OWNER="openkylin"
REPO_NAME="openkylin-skills"
REPO="openkylin/openkylin-skills"
GITEE_API="https://gitee.com/api/v5"
RAW_BASE="https://gitee.com/${REPO}/raw/master"
SCRIPT_VERSION="1.0.0"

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
# Each agent maps to a default skill installation directory.
# Skills are placed as: <base_dir>/<category>/<skill-name>/
declare -A AGENT_DIRS
AGENT_DIRS=(
  ["openclaw"]="${HOME}/.openclaw/skills"
  ["kylin-bot"]="${HOME}/.kylinbot/workspace/skills"
  ["claw"]="${HOME}/.claw/skills"
)

# ============================================================================
# Arguments
# ============================================================================
AGENT=""
SKILL_FILTER=()
CATEGORY_FILTER=""
INSTALL_ALL=false
LIST_ONLY=false
TARGET_DIR=""
DRY_RUN=false
FORCE=false
QUIET=false
GITEE_TOKEN="${GITEE_TOKEN:-}"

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
  echo "  ║   openKylin Skills Installer v${SCRIPT_VERSION}    ║"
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
  local http_code
  http_code=$(curl -fsSL -w '%{http_code}' -o "$tmpfile" \
    --retry 3 --retry-delay 2 --retry-connrefused \
    "$full_url" 2>/dev/null) || http_code="000"

  if [[ "$http_code" == "403" ]]; then
    error "Gitee API rate limit exceeded."
    error "Set GITEE_TOKEN env var to increase rate limit:"
    error "  export GITEE_TOKEN=your_token"
    error "Or get one at: https://gitee.com/personal_access_tokens"
    rm -f "$tmpfile"
    return 1
  elif [[ "$http_code" != "200" ]]; then
    error "API request failed (HTTP ${http_code}): ${url}"
    rm -f "$tmpfile"
    return 1
  fi

  cat "$tmpfile"
  rm -f "$tmpfile"
}

# ============================================================================
# Skill discovery
# ============================================================================

# List all categories
list_categories() {
  local json
  json=$(api_get "${GITEE_API}/repos/${REPO}/contents/skills") || return 1
  echo "$json" | python3 -c "
import json, sys
data = json.load(sys.stdin)
for item in data:
    if item['type'] == 'dir':
        print(item['name'])
"
}

# List skills in a category
list_skills_in_category() {
  local category="$1"
  local json
  json=$(api_get "${GITEE_API}/repos/${REPO}/contents/skills/${category}") || return 1
  echo "$json" | python3 -c "
import json, sys
data = json.load(sys.stdin)
for item in data:
    if item['type'] == 'dir':
        print(item['name'])
"
}

# List all skills: outputs "category/skill-name" per line
list_all_skills() {
  local categories
  categories=$(list_categories) || return 1
  for cat in $categories; do
    local skills
    skills=$(list_skills_in_category "$cat" 2>/dev/null) || continue
    for skill in $skills; do
      echo "${cat}/${skill}"
    done
  done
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

  curl -fsSL --retry 3 --retry-delay 1 \
    "${RAW_BASE}/${remote_path}" -o "$local_path" 2>/dev/null || {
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
download_skill() {
  local category="$1"
  local skill_name="$2"
  local target_base="$3"
  local skill_path="skills/${category}/${skill_name}"
  local target_path="${target_base}/${category}/${skill_name}"

  if [[ "$DRY_RUN" == true ]]; then
    info "[dry-run] Would install: ${category}/${skill_name} -> ${target_path}"
    return 0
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
        download_file "$fpath" "${target_path}/${relpath}" && {
          total_files=$((total_files + 1))
        } || {
          failed_files=$((failed_files + 1))
        }
      elif [[ "$type" == "DIR" ]]; then
        dirs_to_visit+=("$fpath")
      fi
    done <<< "$parsed"
  done

  if [[ $total_files -gt 0 ]]; then
    echo -e "  ${GREEN}✓${NC} ${category}/${skill_name} (${total_files} files)"
  elif [[ $failed_files -gt 0 ]]; then
    echo -e "  ${YELLOW}⚠${NC} ${category}/${skill_name} (partial: ${failed_files} files failed)"
  else
    echo -e "  ${RED}✗${NC} ${category}/${skill_name} (no files downloaded)"
  fi
}

# ============================================================================
# Display functions
# ============================================================================

print_skill_list() {
  banner
  echo -e "${BOLD}Available skills:${NC}"
  echo ""

  local categories
  categories=$(list_categories) || { error "Failed to list categories"; return 1; }

  for cat in $categories; do
    echo -e "  ${BLUE}${BOLD}[${cat}]${NC}"
    local skills
    skills=$(list_skills_in_category "$cat" 2>/dev/null) || continue
    for skill in $skills; do
      echo -e "    • ${skill}"
    done
    echo ""
  done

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
  --agent <name>        Target agent platform (openclaw | kylin-bot | claw)
                        Determines where skills are installed.
                        Can also be set via AGENT env var.

  --skill <name>        Install specific skill(s). Comma-separated for multiple.
                        Example: --skill ukui-volume,ukui-wifi

  --category <name>     Install all skills in a category.
                        Categories: ukui, community, devops, ai, domain, linux-generic

  --all                 Install all skills (default if no --skill or --category given)

  --target <path>       Custom installation directory (overrides --agent default)

  --list                List all available skills without installing

  --dry-run             Show what would be done without actually downloading

  --force               Overwrite existing skills without asking

  --quiet               Suppress info messages

  -h, --help            Show this help message

Environment:
  GITEE_TOKEN           Gitee personal access token for higher API rate limits
                        Get one at: https://gitee.com/personal_access_tokens

Agent platforms:
  openclaw              Skills installed to ~/.openclaw/skills/<category>/<name>/
  kylin-bot             Skills installed to ~/.kylinbot/workspace/skills/<category>/<name>/
  claw                  Skills installed to ~/.claw/skills/<category>/<name>/
  (custom)              Use --target to specify a custom path

Examples:
  # Interactive install (prompts for agent if not specified)
  curl -fsSL https://gitee.com/openkylin/openkylin-skills/raw/master/install.sh | bash

  # Install all UKUI skills for openclaw
  curl -fsSL ... | bash -s -- --agent openclaw --category ukui

  # Install specific skills
  curl -fsSL ... | bash -s -- --agent openclaw --skill ukui-volume,ukui-wifi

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
      --list)
        LIST_ONLY=true; shift ;;
      --dry-run)
        DRY_RUN=true; shift ;;
      --force)
        FORCE=true; shift ;;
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
    echo "  4) custom      (Specify directory)"
    echo ""
    read -rp "Choice [1-4]: " choice
    case "$choice" in
      1) AGENT="openclaw" ;;
      2) AGENT="kylin-bot" ;;
      3) AGENT="claw" ;;
      4)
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
  if [[ -n "$TARGET_DIR" ]]; then
    mkdir -p "$TARGET_DIR"
    return
  fi

  if [[ -n "$AGENT" ]]; then
    if [[ -v "AGENT_DIRS[$AGENT]" ]]; then
      TARGET_DIR="${AGENT_DIRS[$AGENT]}"
      mkdir -p "$TARGET_DIR"
    else
      # Unknown agent: use ~/.<agent>/skills as convention
      TARGET_DIR="${HOME}/.${AGENT}/skills"
      warn "Unknown agent '${AGENT}', using default path: ${TARGET_DIR}"
      mkdir -p "$TARGET_DIR"
    fi
    return
  fi

  error "Cannot determine target directory. Use --agent or --target."
  exit 1
}

# ============================================================================
# Main install logic
# ============================================================================
do_install() {
  local target="$1"
  local installed=0
  local failed=0
  local total=0

  # Case 1: specific skills
  if [[ ${#SKILL_FILTER[@]} -gt 0 ]]; then
    for skill_name in "${SKILL_FILTER[@]}"; do
      # Find which category this skill belongs to
      local found=false
      local all_skills
      all_skills=$(list_all_skills 2>/dev/null) || true

      while IFS= read -r entry; do
        local cat="${entry%%/*}"
        local name="${entry#*/}"
        if [[ "$name" == "$skill_name" ]]; then
          total=$((total + 1))
          download_skill "$cat" "$name" "$target" && installed=$((installed + 1)) || failed=$((failed + 1))
          found=true
          break
        fi
      done <<< "$all_skills"

      if [[ "$found" == false ]]; then
        warn "Skill not found: ${skill_name}"
        failed=$((failed + 1))
      fi
    done

  # Case 2: specific category
  elif [[ -n "$CATEGORY_FILTER" ]]; then
    local skills
    skills=$(list_skills_in_category "$CATEGORY_FILTER" 2>/dev/null) || {
      error "Category not found: ${CATEGORY_FILTER}"
      exit 1
    }
    for skill_name in $skills; do
      total=$((total + 1))
      download_skill "$CATEGORY_FILTER" "$skill_name" "$target" && installed=$((installed + 1)) || failed=$((failed + 1))
    done

  # Case 3: all skills
  else
    local categories
    categories=$(list_categories) || { error "Failed to list categories"; exit 1; }
    for cat in $categories; do
      local skills
      skills=$(list_skills_in_category "$cat" 2>/dev/null) || continue
      for skill_name in $skills; do
        total=$((total + 1))
        download_skill "$cat" "$skill_name" "$target" && installed=$((installed + 1)) || failed=$((failed + 1))
      done
    done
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
  fi
}

# ============================================================================
# Main
# ============================================================================
main() {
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
