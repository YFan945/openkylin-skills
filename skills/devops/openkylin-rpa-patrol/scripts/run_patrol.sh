#!/usr/bin/env bash
# =============================================================
# openKylin 服务栈巡检 —— 原生 RPA 流程运行器
#
# 作用：加载 patrol_flow.json，启动本地网关，调用 iflytek 官方
#       原生执行器 astronverse-executor 真实执行该流程。
#
# 用法：bash scripts/run_patrol.sh
# =============================================================
set -u

SKILL_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
FLOW_JSON="$SKILL_DIR/scripts/patrol_flow.json"
VENV_PY="${RPA_VENV_PY:-/home/openkylin/rpa-executor-venv/bin/python}"
GATEWAY_SRC="${RPA_GATEWAY:-/home/openkylin/WorkBuddy/2026-09-10-22-31-33/rpa-run/gateway.py}"
ATOMS_JSON="${RPA_ATOMS:-/home/openkylin/WorkBuddy/2026-09-10-22-31-33/rpa-run/atoms.json}"
PROJECT_ID="${RPA_PROJECT_ID:-openkylin-rpa-patrol}"

echo "============================================================"
echo " openKylin 服务栈巡检 · 原生 RPA 执行"
echo "============================================================"
echo "  技能目录 : $SKILL_DIR"
echo "  流程定义 : $FLOW_JSON"
echo "  执行器   : $VENV_PY"
echo

# ---------- 前置检查 ----------
if [ ! -f "$FLOW_JSON" ]; then
    echo "  [错误] 找不到流程定义: $FLOW_JSON"; exit 1
fi
if [ ! -f "$GATEWAY_SRC" ]; then
    echo "  [错误] 找不到本地网关: $GATEWAY_SRC"; exit 1
fi
if [ ! -x "$VENV_PY" ] && ! command -v "$VENV_PY" >/dev/null 2>&1; then
    echo "  [错误] 找不到执行器 Python: $VENV_PY"; exit 1
fi

# ---------- 生成网关实例（把流程定义灌进去）----------
RUN_DIR="$SKILL_DIR/.run"
mkdir -p "$RUN_DIR"

python3 - "$FLOW_JSON" "$GATEWAY_SRC" "$RUN_DIR" "$ATOMS_JSON" <<'PY'
import json, os, re, sys
flow_json, gw_src, run_dir, atoms_json = sys.argv[1:5]

flow = json.load(open(flow_json))
src = open(gw_src).read()

# 用技能自带的流程定义替换网关里的示例流程
steps = json.dumps(flow["steps"], ensure_ascii=False, indent=8)
new_flow = 'FLOW = ' + steps
src2, n = re.subn(r'FLOW\s*=\s*\[.*?\n\]', new_flow, src, count=1, flags=re.S)
if n == 0:
    print("  [警告] 未能替换网关中的 FLOW，沿用网关内置流程")

# project_id 也替换掉
src2 = src2.replace("openkylin-demo-001", flow.get("project_id", "openkylin-rpa-patrol"))

# 网关原本用相对路径找 atoms.json，复制出来后路径失效 —— 改成绝对路径
src2 = re.sub(
    r'os\.path\.join\(\s*BASE\s*,\s*["\']atoms\.json["\']\s*\)',
    '"%s"' % atoms_json.replace("\\", "/"),
    src2,
)
if "ATOMS" in src2 and atoms_json.replace("\\", "/") in src2:
    print(f"  [OK] 原子定义指向: {atoms_json}")

out = os.path.join(run_dir, "gateway_runtime.py")
open(out, "w").write(src2)
print(f"  [OK] 已生成网关实例: {out}  （{len(flow['steps'])} 个步骤）")
for s in flow["steps"]:
    print(f"        - {s['id']}  {s['key']:<38s} {s['title']}")
PY

if [ $? -ne 0 ]; then echo "  [错误] 网关实例生成失败"; exit 1; fi
echo

# ---------- 启动网关 ----------
pkill -f "gateway_runtime.py" >/dev/null 2>&1
sleep 1
cd "$RUN_DIR" || exit 1
nohup python3 gateway_runtime.py > gateway.log 2>&1 &
GW_PID=$!
sleep 2

if ! kill -0 "$GW_PID" 2>/dev/null; then
    echo "  [错误] 网关启动失败，日志："; tail -10 "$RUN_DIR/gateway.log"; exit 1
fi
echo "  [OK] 本地网关已启动 (pid=$GW_PID, 端口 13159)"

# ---------- 运行原生执行器 ----------
LOG="$RUN_DIR/logs/executor-$(date +%F).log"
mkdir -p "$RUN_DIR/logs"
BEFORE=$( [ -f "$LOG" ] && wc -l < "$LOG" || echo 0 )

VER=$(date +%s)
echo "  [..] 执行器运行中 (project=$PROJECT_ID version=$VER)"
env -u http_proxy -u https_proxy -u HTTP_PROXY -u HTTPS_PROXY \
    no_proxy="127.0.0.1,localhost" NO_PROXY="127.0.0.1,localhost" \
    "$VENV_PY" -m astronverse.executor \
    --project_id "$PROJECT_ID" --mode RUN --version "$VER" \
    --port 13158 --gateway_port 13159 --log_ws n --wait_web_ws n \
    > "$RUN_DIR/executor.out" 2>&1

kill $GW_PID >/dev/null 2>&1

# ---------- 输出结果 ----------
echo
echo "============================================================"
if [ -f "$LOG" ]; then
    echo " 执行日志（本次新增）:"
    tail -n "+$((BEFORE + 1))" "$LOG" 2>/dev/null | grep -E "ExecuteStatus|ERROR|Exception" | tail -6 | sed 's/^/   /'
fi
echo "============================================================"
if grep -q "ExecuteStatus.SUCCESS" "$LOG" 2>/dev/null; then
    echo "  ✅ 巡检流程执行成功"
    echo "  报告输出: $RUN_DIR"
    exit 0
else
    echo "  ❌ 未检测到成功标志，完整输出："
    tail -20 "$RUN_DIR/executor.out" 2>/dev/null | sed 's/^/   /'
    exit 1
fi
