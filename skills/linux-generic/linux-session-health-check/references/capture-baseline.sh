#!/usr/bin/env bash
#
# capture-baseline.sh — 采集锁屏/桌面基线截图（在被测桌面的真实会话中运行）
#
# 用法：
#   bash capture-baseline.sh unlocked [标签]   # 当前为正常桌面时采集
#   bash capture-baseline.sh locked   [标签]   # 当前为锁屏界面时采集
#
# 建议每个桌面环境采集 3 张以上 unlocked 基线（不同壁纸/窗口布局），
# 1-2 张 locked 基线。基线文件供 lockscreen_match.py 比对使用。
#
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DEFAULT_BASELINE_DIR="$(cd "$SCRIPT_DIR/.." && pwd)/baselines"

STATE="${1:-}"
TAG="${2:-default}"
BASELINE_DIR="${SHC_BASELINE_DIR:-$DEFAULT_BASELINE_DIR}"

case "$STATE" in
  locked|unlocked) ;;
  *)
    echo "用法: bash capture-baseline.sh <locked|unlocked> [标签]" >&2
    exit 2
    ;;
esac

mkdir -p "$BASELINE_DIR"
ts="$(date +%Y%m%d-%H%M%S)"
out="$BASELINE_DIR/${STATE}_${TAG}_${ts}.png"

# 优先 self；self 不是图形会话时给出明确提示
sid="$(loginctl show-session self -p Id --value 2>/dev/null || true)"
[ -n "$sid" ] || { echo "无法确定当前会话（不在 logind 会话中运行？）" >&2; exit 1; }
stype="$(loginctl show-session "$sid" -p Type --value 2>/dev/null || true)"
case "$stype" in
  wayland)
    command -v grim >/dev/null || { echo "缺少 grim（Wayland 截图工具）" >&2; exit 1; }
    : "${XDG_RUNTIME_DIR:=/run/user/$(id -u)}"
    : "${WAYLAND_DISPLAY:?未设置 WAYLAND_DISPLAY，请在桌面会话终端中运行}"
    grim -t png "$out"
    ;;
  x11)
    command -v xwd >/dev/null || { echo "缺少 xwd（x11-apps）" >&2; exit 1; }
    command -v convert >/dev/null || { echo "缺少 ImageMagick convert" >&2; exit 1; }
    : "${DISPLAY:?未设置 DISPLAY，请在桌面会话终端中运行}"
    xwd -root -silent -display "$DISPLAY" | convert xwd:- "$out"
    ;;
  *)
    echo "当前会话 Type=$stype，不是 wayland/x11 图形会话" >&2
    exit 1
    ;;
esac

cat <<EOF
已保存基线: $out
下一步建议:
  - 更换壁纸/窗口布局后多采几张 unlocked 基线
  - 采集另一状态时请先手动切换桌面状态
  - 用 session-health-check.sh 实跑一次，根据 d_locked/d_unlocked 校准 --max-locked-dist/--margin
EOF
