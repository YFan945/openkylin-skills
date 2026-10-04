#!/usr/bin/env bash
#
# session-health-check.sh
# Linux 无人值守桌面会话健康前置检查：check -> 判别 -> (可选)恢复
# 配套技能：linux-session-health-check（openkylin-skills）
#
# 默认只读：仅查询属性与截图。写操作（loginctl activate / unlock-session）
# 必须显式加 --recover / --unlock。
#
# stdout：一行 KEY=VALUE 结果；stderr：过程日志。
# 退出码：0 HEALTHY | 1 LOCKED | 2 INACTIVE | 3 RECOVERED | 4 UNKNOWN/ERROR
#
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DEFAULT_BASELINE_DIR="$(cd "$SCRIPT_DIR/.." && pwd)/baselines"

SESSION_ID=""
TARGET_USER=""
BASELINE_DIR="$DEFAULT_BASELINE_DIR"
RECOVER=0
ALLOW_UNLOCK=0
KEEP_SHOT=0
MAX_LOCKED_DIST=12
MARGIN=8
ACTIVATE_TIMEOUT=10

usage() {
  cat <<'EOF'
Usage: session-health-check.sh [options]

  -s, --session <id>       指定 logind 会话 ID（默认自动发现图形会话）
  -u, --user <name>        自动发现时只考虑该用户的会话
  -b, --baseline-dir <d>   基线截图目录（默认：技能目录/baselines）
      --recover            Active=no 时执行 loginctl activate 恢复
      --unlock             判定锁屏后尝试 loginctl unlock-session（需锁屏程序响应）
      --keep-shot          保留本次截图（默认退出时清理）
      --max-locked-dist N  锁屏 dHash 最大距离（默认 12，需按基线校准）
      --margin N            锁屏/桌面基线最小距离差（默认 8）
      --activate-timeout N activate 后等待 Active=yes 的秒数（默认 10）
  -h, --help               显示帮助

退出码：0 HEALTHY  1 LOCKED  2 INACTIVE  3 RECOVERED  4 UNKNOWN/ERROR
EOF
}

while [ $# -gt 0 ]; do
  case "$1" in
    -s|--session) SESSION_ID="$2"; shift 2;;
    -u|--user) TARGET_USER="$2"; shift 2;;
    -b|--baseline-dir) BASELINE_DIR="$2"; shift 2;;
    --recover) RECOVER=1; shift;;
    --unlock) ALLOW_UNLOCK=1; shift;;
    --keep-shot) KEEP_SHOT=1; shift;;
    --max-locked-dist) MAX_LOCKED_DIST="$2"; shift 2;;
    --margin) MARGIN="$2"; shift 2;;
    --activate-timeout) ACTIVATE_TIMEOUT="$2"; shift 2;;
    -h|--help) usage; exit 0;;
    *) echo "未知参数: $1" >&2; usage; exit 4;;
  esac
done

log()  { printf '[shc] %s\n' "$*" >&2; }
warn() { printf '[shc] WARN: %s\n' "$*" >&2; }

# ---- 结果输出 ----
V_SESSION=""; V_NAME=""; V_TYPE=""; V_CLASS=""; V_STATE=""; V_ACTIVE=""
V_HINT=""; V_REMOTE=""; V_SEAT=""; V_DL=""; V_DU=""; V_STD=""
V_SHOT=""; V_NOTE=""

emit() {
  local verdict="$1"
  printf 'verdict=%s session=%s name=%s type=%s class=%s state=%s active=%s locked_hint=%s remote=%s seat=%s d_locked=%s d_unlocked=%s std=%s shot=%s note=%s\n' \
    "$verdict" "$V_SESSION" "$V_NAME" "$V_TYPE" "$V_CLASS" "$V_STATE" "$V_ACTIVE" \
    "$V_HINT" "$V_REMOTE" "$V_SEAT" "$V_DL" "$V_DU" "$V_STD" "$V_SHOT" "$V_NOTE"
}

fail() { # $1=note
  V_NOTE="$1"
  emit UNKNOWN
  exit 4
}

TMPDIR_SHOT=""
SHOT_SEQ=0
cleanup() {
  if [ -n "$TMPDIR_SHOT" ] && [ "$KEEP_SHOT" -eq 0 ]; then
    rm -rf "$TMPDIR_SHOT" 2>/dev/null || true
  fi
}
trap cleanup EXIT

need_cmd() { command -v "$1" >/dev/null 2>&1 || fail "缺少命令: $1"; }

get_prop() { # $1=属性文本 $2=key
  awk -F= -v k="$2" '$1==k { sub("^" k "=", ""); print; exit }' <<<"$1"
}

# ---- 步骤 1：定位图形会话 ----
resolve_session() {
  if [ -n "$SESSION_ID" ]; then
    loginctl show-session "$SESSION_ID" -p Id --value >/dev/null 2>&1 \
      || fail "会话不存在: $SESSION_ID"
    printf '%s\n' "$SESSION_ID"
    return
  fi

  local selfid stype
  selfid="$(loginctl show-session self -p Id --value 2>/dev/null || true)"
  if [ -n "$selfid" ]; then
    stype="$(loginctl show-session "$selfid" -p Type --value 2>/dev/null || true)"
    case "$stype" in
      wayland|x11) printf '%s\n' "$selfid"; return;;
    esac
  fi

  local candidates=() line sid name type cls seat remote
  while read -r line; do
    [ -n "$line" ] || continue
    sid="${line%% *}"
    type="$(loginctl show-session "$sid" -p Type --value 2>/dev/null || true)"
    cls="$(loginctl show-session "$sid" -p Class --value 2>/dev/null || true)"
    seat="$(loginctl show-session "$sid" -p Seat --value 2>/dev/null || true)"
    remote="$(loginctl show-session "$sid" -p Remote --value 2>/dev/null || true)"
    name="$(loginctl show-session "$sid" -p Name --value 2>/dev/null || true)"
    case "$type" in wayland|x11) ;; *) continue;; esac
    [ "$cls" = "user" ] || continue
    [ -n "$seat" ] || continue
    [ "$remote" = "no" ] || continue
    if [ -n "$TARGET_USER" ] && [ "$name" != "$TARGET_USER" ]; then continue; fi
    candidates+=("$sid")
  done < <(loginctl list-sessions --no-legend)

  if [ "${#candidates[@]}" -eq 0 ]; then
    fail "未发现带 seat 的本地图形用户会话（可用 -s 指定会话，或用 -u 指定用户）"
  fi
  if [ "${#candidates[@]}" -gt 1 ]; then
    fail "发现多个图形会话: ${candidates[*]}，请用 -s 显式指定"
  fi
  printf '%s\n' "${candidates[0]}"
}

read_props() { # $1=sid
  local sid="$1" p
  p="$(loginctl show-session "$sid" \
        -p Id -p Name -p Type -p Class -p State -p Active -p LockedHint \
        -p Remote -p Seat -p VTNr -p Leader 2>/dev/null)" || fail "无法读取会话 $sid 属性"
  V_SESSION="$(get_prop "$p" Id)"
  V_NAME="$(get_prop "$p" Name)"
  V_TYPE="$(get_prop "$p" Type)"
  V_CLASS="$(get_prop "$p" Class)"
  V_STATE="$(get_prop "$p" State)"
  V_ACTIVE="$(get_prop "$p" Active)"
  V_HINT="$(get_prop "$p" LockedHint)"
  V_REMOTE="$(get_prop "$p" Remote)"
  V_SEAT="$(get_prop "$p" Seat)"
  V_LEADER="$(get_prop "$p" Leader)"
}

# ---- 步骤 3：激活会话 ----
activate_session() { # $1=sid
  local sid="$1" i
  log "Active=no，执行 loginctl activate $sid"
  if ! loginctl activate "$sid" 2>/dev/null; then
    fail "loginctl activate 失败：通常需要 root 或 polkit 授权（org.freedesktop.login1.manage）"
  fi
  i=0
  while [ "$(loginctl show-session "$sid" -p Active --value 2>/dev/null || true)" != "yes" ]; do
    sleep 1
    i=$((i + 1))
    if [ "$i" -ge "$ACTIVATE_TIMEOUT" ]; then
      fail "activate 后等待 ${ACTIVATE_TIMEOUT}s 仍为 Active=no"
    fi
  done
  log "会话已恢复到前台（耗时 ${i}s）"
}

# 从会话 leader 进程环境取变量（需同用户或 root）
session_env_value() { # $1=pid $2=env-name
  local pid="$1" key="$2"
  [ -r "/proc/$pid/environ" ] || return 0
  tr '\0' '\n' < "/proc/$pid/environ" 2>/dev/null \
    | awk -F= -v k="$key" '$1==k { print substr($0, length(k)+2); exit }'
}

# 构造以会话属主身份运行截图命令的前缀
build_run_as() { # 结果写入全局 RUN_AS 数组；环境变量前缀写入 RUN_ENV 关联数组
  RUN_AS=()
  local target_uid current_uid
  target_uid="$(id -u "$V_NAME" 2>/dev/null || true)"
  current_uid="$(id -u)"
  if [ -n "$target_uid" ] && [ "$current_uid" != "$target_uid" ]; then
    if [ "$current_uid" != "0" ]; then
      fail "跨用户截图需以 root 运行（当前用户与会话属主 $V_NAME 不同）"
    fi
    need_cmd runuser
    RUN_AS=(runuser -u "$V_NAME" --)
  fi
}

# ---- 步骤 4：截图 ----
capture_shot() {
  need_cmd python3
  if [ -z "$TMPDIR_SHOT" ]; then
    TMPDIR_SHOT="$(mktemp -d /tmp/shc-XXXXXX)"
    chmod 777 "$TMPDIR_SHOT"
  fi
  SHOT_SEQ=$((SHOT_SEQ + 1))
  V_SHOT="$TMPDIR_SHOT/shot-${SHOT_SEQ}.png"

  local rt wd disp err
  case "$V_TYPE" in
    wayland)
      need_cmd grim
      rt="${XDG_RUNTIME_DIR:-$(session_env_value "$V_LEADER" XDG_RUNTIME_DIR)}"
      wd="${WAYLAND_DISPLAY:-$(session_env_value "$V_LEADER" WAYLAND_DISPLAY)}"
      [ -n "$rt" ] || fail "无法确定 XDG_RUNTIME_DIR：请在目标会话环境中运行，或显式导出该变量"
      [ -n "$wd" ] || fail "无法确定 WAYLAND_DISPLAY：请在目标会话环境中运行，或显式导出该变量"
      log "grim 截图（XDG_RUNTIME_DIR=$rt WAYLAND_DISPLAY=$wd）"
      if ! err=$("${RUN_AS[@]}" env XDG_RUNTIME_DIR="$rt" WAYLAND_DISPLAY="$wd" \
                   grim -t png "$V_SHOT" 2>&1); then
        warn "$err"
        fail "grim 截图失败（合成器不支持 screencopy/锁屏期禁止抓屏/环境变量不正确），不能据此推断锁屏"
      fi
      ;;
    x11)
      need_cmd xwd
      need_cmd convert
      disp="${DISPLAY:-$(session_env_value "$V_LEADER" DISPLAY)}"
      [ -n "$disp" ] || fail "无法确定 DISPLAY：请在目标会话环境中运行，或显式导出该变量"
      log "xwd 截图（DISPLAY=$disp）"
      if ! err=$("${RUN_AS[@]}" env DISPLAY="$disp" \
                   xwd -root -silent -display "$disp" 2>/dev/null \
                   | convert xwd:- "$V_SHOT" 2>&1); then
        warn "$err"
        fail "xwd/convert 截图失败（X 授权/环境变量不正确），不能据此推断锁屏"
      fi
      ;;
    *)
      fail "不支持的会话类型 Type=$V_TYPE（仅支持 wayland/x11）"
      ;;
  esac
  [ -s "$V_SHOT" ] || fail "截图文件为空"
}

# ---- 步骤 4b：图像比对，设置 V_DL/V_DU/V_STD，返回 0 解锁 1 锁屏 4 未知 ----
detect_lock() {
  local out rc
  out="$(python3 "$SCRIPT_DIR/lockscreen_match.py" \
           --shot "$V_SHOT" --baselines "$BASELINE_DIR" \
           --max-locked-dist "$MAX_LOCKED_DIST" --margin "$MARGIN" 2>&1)" || rc=$?
  rc="${rc:-0}"
  local label
  label="${out%% *}"
  V_DL="$(sed -n 's/.*d_locked=\([0-9]*\).*/\1/p' <<<"$out")"
  V_DU="$(sed -n 's/.*d_unlocked=\([0-9]*\).*/\1/p' <<<"$out")"
  V_STD="$(sed -n 's/.*std=\([0-9.]*\).*/\1/p' <<<"$out")"
  case "$label" in
    LOCKED) return 1;;
    UNLOCKED) return 0;;
    *) V_NOTE="$(sed -n 's/^UNKNOWN //p' <<<"$out")"; return 4;;
  esac
}

# ============================ 主流程 ============================
need_cmd loginctl

V_SESSION="$(resolve_session)"
read_props "$V_SESSION"

[ "$V_REMOTE" = "no" ] || fail "远程会话（Remote=yes）无本地 seat，截图与 activate 不适用"
[ -n "$V_SEAT" ] || fail "会话没有关联 seat（非图形登录会话）"
case "$V_TYPE" in wayland|x11) ;; *) fail "非 wayland/x11 图形会话 Type=$V_TYPE";; esac

# seat 前台会话旁证
AS_RAW="$(loginctl show-seat "$V_SEAT" -p ActiveSession --value 2>/dev/null || true)"
AS_ID="${AS_RAW%% *}"
if [ -n "$AS_ID" ] && [ "$AS_ID" != "$V_SESSION" ]; then
  AS_CLASS="$(loginctl show-session "$AS_ID" -p Class --value 2>/dev/null || true)"
  V_NOTE="foreground session=$AS_ID class=$AS_CLASS"
fi

RECOVERED=0
if [ "$V_ACTIVE" != "yes" ]; then
  if [ "$RECOVER" -ne 1 ]; then
    emit INACTIVE
    exit 2
  fi
  activate_session "$V_SESSION"
  RECOVERED=1
  # 重新读取状态（V_NOTE 保留前台旁证之外的信息）
  read_props "$V_SESSION"
fi

build_run_as
capture_shot

# 注意：脚本头部 set -e，不能写 `detect_lock; rc_detect=$?`——detect_lock 返回
# 非 0 时 set -e 会立即退出，连 emit 都跳过（调用方拿不到结果行）。
# `|| rc_detect=$?` 既不被 set -e 中断，又能拿到真实退出码（0 桌面 / 1 锁屏 / 4 判不准）。
rc_detect=0
detect_lock || rc_detect=$?
if [ "$rc_detect" -eq 0 ]; then
  if [ "$RECOVERED" -eq 1 ]; then emit RECOVERED; exit 3; fi
  emit HEALTHY
  exit 0
fi
if [ "$rc_detect" -eq 4 ]; then
  emit UNKNOWN
  exit 4
fi

# LOCKED
if [ "$ALLOW_UNLOCK" -eq 1 ]; then
  log "画面判定为锁屏，尝试 loginctl unlock-session（锁屏程序可能不响应）"
  if loginctl unlock-session "$V_SESSION" 2>/dev/null; then
    sleep 2
    capture_shot
    rc_detect2=0
    detect_lock || rc_detect2=$?
    if [ "$rc_detect2" -eq 0 ]; then
      emit RECOVERED
      exit 3
    fi
    if [ "$rc_detect2" -eq 4 ]; then
      emit UNKNOWN
      exit 4
    fi
  fi
  warn "unlock-session 未使画面离开锁屏（锁屏程序未响应 Unlock 信号）"
fi

emit LOCKED
exit 1
