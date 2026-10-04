# 无人值守场景可抄模板（CI 回归 / 批量巡检 / RPA 交付）

> 面向直接写脚本或集成 AstronRPA engine 的技术用户。三个模板覆盖最常见的
> 无人值守落地场景，命令参数与本套件脚本当前版本一致，复制后按注释调整即可。
> 退出码约定（`session_guard.py`）：`0` HEALTHY｜`1` LOCKED｜`2` INACTIVE｜
> `3` RECOVERED｜`4` UNKNOWN / NEEDS_VISUAL / ERROR。
> `probe_channels.py`：`0` 存在可用截图通道；`4` 无图形会话或无可用通道。
> `visual_verify.py`：`0` 成功 / 全部断言通过；`1` report 中存在 no；`4` 参数或环境错误。

## 0. 公共前置：定位 seat 上的图形会话并导出环境

无人值守任务多由 SSH、cron、CI 或 systemd 拉起，初始环境里没有
`DISPLAY`/`WAYLAND_DISPLAY`。下面这段只读函数三个场景共用（仅查询 loginctl
与 `/proc`，不做任何写操作）：

```bash
# 输出 seat 上所有图形 user 会话：SID|TYPE|ACTIVE|SEAT|LEADER|NAME，Active=yes 的优先
list_graphical_sessions() {
  for sid in $(loginctl list-sessions --no-legend | awk '{print $1}'); do
    eval "$(loginctl show-session "$sid" -p Type -p Class -p Active -p Seat -p Leader -p Name 2>/dev/null)"
    case "${Type}:${Class}:${Seat}" in
      wayland:user:seat*|x11:user:seat*)
        printf '%s|%s|%s|%s|%s|%s\n' "$sid" "$Type" "$Active" "$Seat" "$Leader" "$Name" ;;
    esac
  done
}

# 取一个图形会话的环境变量导出语句（优先 Active=yes）；leader environ 不可读时用 UID 兜底
export_session_env() {
  local line sid type active leader name uid
  line="$(list_graphical_sessions | sort -t'|' -k3 -r | head -1)"
  sid="${line%%|*}"; rest="${line#*|}"; type="${rest%%|*}"
  rest="${rest#*|}"; active="${rest%%|*}"; rest="${rest#*|}"
  rest="${rest#*|}"; leader="${rest%%|*}"; name="${rest##*|}"
  [ -n "$sid" ] || { echo "NO_GRAPHICAL_SESSION" >&2; return 1; }
  echo "SESSION_ID=$sid SESSION_TYPE=$type SESSION_ACTIVE=$active"
  local envf="/proc/$leader/environ"
  if [ -r "$envf" ]; then
    tr '\0' '\n' < "$envf" | grep -E '^(XDG_RUNTIME_DIR|WAYLAND_DISPLAY|DISPLAY)='
  else
    # 兜底：loginctl 取 UID，socket 名按运行目录实际文件探测
    uid="$(loginctl show-user "$name" -p UID --value 2>/dev/null)"
    echo "XDG_RUNTIME_DIR=/run/user/$uid"
    [ "$type" = wayland ] && ls "/run/user/$uid"/wayland-* >/dev/null 2>&1 \
      && echo "WAYLAND_DISPLAY=$(basename "$(ls "/run/user/$uid"/wayland-* | head -1)")"
  fi
}

# 用法：
# eval "$(export_session_env | grep -E '^(XDG_RUNTIME_DIR|WAYLAND_DISPLAY|DISPLAY)=')"
# export XDG_SESSION_TYPE="$SESSION_TYPE"
```

> 注意：Wayland 下不要习惯性 `export DISPLAY=:0`——rootless Xwayland 常挂在
> `:1` 且只能操作 X11 窗口；纯 Wayland 界面必须用 `WAYLAND_DISPLAY` + grim。
> 跨用户访问需 root（脚本内部用 `runuser -u <user>` 降权抓图）。

## 1. 场景一：CI / 定时 GUI 回归（单机，允许恢复会话）

要点：开跑前探通道，每批用例前过门禁并允许 `--recover`，锁屏/失活一律记为
**环境无效（BLOCKED）而非测试通过**，关键步骤后视觉回读，证据随 CI 产物归档。

```bash
#!/usr/bin/env bash
# ci_gui_regression.sh —— 放入 CI 的 before_script 与用例调度之间
set -u
SKILLS=/opt/openkylin-skills/skills/linux-generic          # 按实际安装位置改
PROBE="$SKILLS/linux-capture-injection-probe/scripts/probe_channels.py"
GUARD="$SKILLS/linux-session-health-check/scripts/session_guard.py"
VERIFY="$SKILLS/linux-ui-visual-verify/scripts/visual_verify.py"
WORK="$PWD/automation-evidence"; mkdir -p "$WORK"
RC=0

# 1) 接入图形会话；纯 tty（如 SSH 里没接图形会话）直接失败，不产生假结果
eval "$(export_session_env | grep -E '^(XDG_RUNTIME_DIR|WAYLAND_DISPLAY|DISPLAY)=')" \
  || { echo "::error::no graphical session, abort"; exit 4; }
export XDG_SESSION_TYPE="$SESSION_TYPE"

# 2) 通道探测 + 真抓一帧；rc=4 说明环境不具备 GUI 自动化条件
python3 "$PROBE" --probe-live > "$WORK/channels.json" || {
  echo "::error::capture/injection channel unavailable, see channels.json"; exit 4; }

# 3) 每批用例前的会话门禁（允许自动恢复失活会话；不自动解锁）
guard_batch() {
  local batch="$1"
  python3 "$GUARD" --json --recover \
    --evidence-dir "$WORK/gate" > "$WORK/gate-$batch.json"
  local rc=$?
  case $rc in
    0|3) return 0 ;;                                   # HEALTHY / RECOVERED，放行
    1)   echo "BLOCKED:session-locked:$batch";  return 20 ;;
    2)   echo "BLOCKED:session-inactive:$batch"; return 21 ;;
    4)
      # NEEDS_VISUAL：读截图做视觉判锁（二选一，见下注）
      local shot; shot="$(python3 -c "import json,sys;print(json.load(open('$WORK/gate-$batch.json')).get('shot',''))")"
      visual_lock_judgement "$shot" || { echo "BLOCKED:locked-by-vision:$batch"; return 22; }
      return 0 ;;
  esac
}

# 视觉判锁的两种接法：
#  A. 无大模型：门禁直接用 dHash 模式，需事先采集锁屏/桌面基线：
#       python3 "$GUARD" --json --recover --lock-mode dhash \
#         --baseline-dir /etc/automation/lock-baselines --keep-shot
#  B. 有多模态 Agent / RPA CV：把上面 shot 路径交给 Agent 回答
#     “是否锁屏界面 yes/no”，yes 则按锁屏处置（本函数由编排层实现）。
visual_lock_judgement() {
  # fail-closed 占位：未接入判读方时返回非零，使 guard_batch 的 rc=4 分支按
  # BLOCKED 处置（return 22），杜绝"看起来有门禁、实际 rc=4 默认放行"。
  # 接入后应改为：判定为桌面→return 0；判定为锁屏→return 非 0。
  echo "::error::visual_lock_judgement 未接入判读方，按判不准处理（禁止默认放行）" >&2
  return 1
}

# fail-closed 占位：接入你的多模态/CV 判读方；未接入时返回 uncertain，
# 使 run_case 的 `[ "$verdict" = yes ] || RC=1` 判定为失败而非默认通过。
ask_multimodal() {
  echo "::error::ask_multimodal 未接入判读方，按判不准处理（禁止默认放行）" >&2
  echo uncertain
}

# 4) 单条用例：操作后视觉回读，而不是只信 RPA 原子返回码
run_case() {
  local case_id="$1" question="$2"
  # ... 此处执行 RPA 流程原子（经 AstronRPA engine / ydotool / 应用 CLI）...
  python3 "$VERIFY" capture --root "$WORK/cases" --case "$case_id" --question "$question" >/dev/null || return 4
  python3 "$VERIFY" prepare --root "$WORK/cases" --case "$case_id" >/dev/null
  local verdict
  verdict="$(ask_multimodal "$WORK/cases/$case_id" "$question")"   # yes/no/uncertain
  python3 "$VERIFY" record --root "$WORK/cases" --case "$case_id" \
    --verdict "$verdict" --tag ci-agent >/dev/null
  [ "$verdict" = yes ] || RC=1                          # no/uncertain 都判失败
}

guard_batch batch-01 || exit $?                         # 环境无效：整条流水线红，但含义明确
run_case CASE-001 "导出成功的提示弹窗是否出现？"
run_case CASE-002 "列表第一行状态是否为已提交？"
python3 "$VERIFY" report --root "$WORK/cases" > "$WORK/report.json" || RC=1
exit $RC                                                # 证据目录 automation-evidence/ 随 CI artifacts 归档
```

退出码处理速查：

| 门禁 rc | 含义 | CI 正确动作 |
|---|---|---|
| 0/3 | 健康 / 已自动恢复 | 继续 |
| 1 | 锁屏（或视觉确认锁屏） | 批次标 **BLOCKED**，不计通过、不计失败，单独统计环境问题 |
| 2 | 失活且恢复失败 | BLOCKED，告警值班人 |
| 4 | NEEDS_VISUAL/无法判定 | 必须完成视觉判读再决定，**禁止默认放行** |

## 2. 场景二：成百台终端批量只读巡检（绝不恢复、绝不打扰前台）

与场景一的关键差别：**不带 `--recover`/`--unlock`**，锁屏/失活/活跃一律如实
分类；活跃会话即使要操作也必须人工确认，避免抢走正在使用终端的人的屏幕。

主控端（管理机）逐台 SSH 下发只读检查：

```bash
#!/usr/bin/env bash
# fanout_inspect.sh hosts.txt
mkdir -p reports
while read -r host; do
  [ -z "$host" ] && continue
  ssh -o ConnectTimeout=8 -o BatchMode=yes "$host" 'bash -s' \
    < remote_inspect.sh > "reports/$host.json" 2>"reports/$host.err"
  echo "$host rc=$?"
done < "${1:-hosts.txt}"
# 汇总：jq -s 'group_by(.status) ...' 或交给中心侧多模态批量判图
```

被控端 `remote_inspect.sh`（只在目标机上查询与抓图）：

```bash
#!/usr/bin/env bash
set -u
SKILLS=/opt/openkylin-skills/skills/linux-generic
PROBE="$SKILLS/linux-capture-injection-probe/scripts/probe_channels.py"
GUARD="$SKILLS/linux-session-health-check/scripts/session_guard.py"
OUT="$(mktemp -d)"

# 通道体检（这台机到底有什么截图工具），不做 live 注入
python3 "$PROBE" > "$OUT/channels.json" 2>/dev/null

# 只读门禁：自动发现图形会话，绝不 activate
eval "$(export_session_env | grep -E '^(XDG_RUNTIME_DIR|WAYLAND_DISPLAY|DISPLAY)=')" || {
  echo "{\"status\":\"NO_GRAPHICAL_SESSION\"}"; rm -rf "$OUT"; exit 0; }
export XDG_SESSION_TYPE="$SESSION_TYPE"

python3 "$GUARD" --json --evidence-dir "$OUT" > "$OUT/gate.json" 2>/dev/null
rc=$?
case $rc in
  0) status=HEALTHY ;;
  1) status=LOCKED ;;          # 锁屏：跳过业务判读，如实上报
  2) status=INACTIVE ;;        # 失活/停在登录界面：跳过，绝不远程激活
  4) status=NEEDS_VISUAL ;;    # 交中心侧判读；看不清就 UNKNOWN，不猜
esac

shot=""
[ "$status" = HEALTHY -o "$status" = NEEDS_VISUAL ] && \
  shot="$(python3 -c "import json;print(json.load(open('$OUT/gate.json')).get('shot',''))" 2>/dev/null)"

# 回传前脱敏：缩到 480 宽 + 强模糊，只保留“有无错误弹窗/业务窗口在不在”的判读信息
blurred=""
if [ -n "$shot" ] && [ -s "$shot" ]; then
  blurred="$OUT/screen-blurred.png"
  python3 - "$shot" "$blurred" <<'PY'
import sys
from PIL import Image, ImageFilter
im = Image.open(sys.argv[1]).convert("RGB")
w, h = im.size
im.resize((480, round(480*h/w))).filter(ImageFilter.GaussianBlur(radius=18)).save(sys.argv[2])
PY
fi

python3 - "$status" "$OUT/channels.json" "$blurred" <<'PY'
import json, sys, base64, os
status, ch, img = sys.argv[1:4]
rec = {"status": status, "channels": json.load(open(ch))}
if img and os.path.getsize(img):                       # 体量大时改为对象存储 + 预签名链接
    rec["blurred_shot_b64"] = base64.b64encode(open(img, "rb").read()).decode()
print(json.dumps(rec, ensure_ascii=False))
PY
rm -rf "$OUT"
```

巡检分类口径（建议直接做成报表字段）：`HEALTHY` 可进一步做业务判读；
`LOCKED`/`INACTIVE` 跳过且不计异常；`NO_GRAPHICAL_SESSION`（如纯文本 VT、
SSH-only 机器）单独归类；`NEEDS_VISUAL` 一律走人工或中心多模态，
**判不准就是判不准，严禁默认“正常”**。

## 3. 场景三：AstronRPA `Script.module` 原生集成（7×24 业务流程交付）

engine 的 `Script.module` 原子以 importlib 加载外部 Python 模块并调用
`main(**kwargs)`。因此三个脚本可**不经 shell** 直接在流程里被调用，
返回结构化 dict（不是只能解析 stdout）。下例可存为技能脚本挂载到流程：

```python
# rpa_session_safeguard.py —— 被 AstronRPA 的 Script.module 原子调用
import os, sys, ctypes

# 技能安装路径下的三个 scripts 目录（按实际部署位置调整）
_ROOT = "/opt/openkylin-skills/skills/linux-generic"
sys.path.insert(0, _ROOT + "/linux-capture-injection-probe/scripts")
sys.path.insert(0, _ROOT + "/linux-session-health-check/scripts")
sys.path.insert(0, _ROOT + "/linux-ui-visual-verify/scripts")
import probe_channels  # noqa: E402
import session_guard   # noqa: E402
import visual_verify   # noqa: E402

EVIDENCE = "/var/lib/rpa/evidence"          # 建议放在持久化、受控目录，勿放 /tmp 长期留存


class EnvironmentBlocked(RuntimeError):
    """环境无效：流程应当中止并重试/告警，而不是继续跑空。"""


def preflight(live=True):
    """开跑前通道体检。返回推荐通道 dict；不可用直接抛错。"""
    rep = probe_channels.main(probe_live=live)
    if rep.get("exit_code") != 0:
        raise EnvironmentBlocked("no graphical capture channel: %s" % rep.get("warnings"))
    return rep["recommendation"]


def gate(recover=True, baseline_dir=""):
    """操作前会话门禁。
    无大模型环境：传 baseline_dir 走 dHash，脚本直接给 LOCKED/HEALTHY 结论。
    多模态环境：用默认 agent 模式，NEEDS_VISUAL 时把 shot 路径返回给 Astron Agent 判读。
    """
    kw = dict(recover=recover, evidence_dir=EVIDENCE, json_output=True)
    if baseline_dir:
        kw.update(lock_mode="dhash", baseline_dir=baseline_dir, keep_shot=True)
    r = session_guard.main(**kw)
    v = r["verdict"]
    if v in ("HEALTHY", "RECOVERED"):
        return r
    if v == "LOCKED":
        raise EnvironmentBlocked("session locked: %s" % r.get("note", ""))
    if v == "INACTIVE":
        raise EnvironmentBlocked("session inactive and not recovered")
    if v == "NEEDS_VISUAL":
        # 交回上层：Agent 看 r["shot"] 回答是否锁屏；本模块不替它猜
        return r
    raise EnvironmentBlocked("session state unknown: %s" % r.get("note"))


def verify_after_action(case_id, question, verdict):
    """操作后视觉回读：capture/prepare 由本模块做，verdict 由 Agent/CV 给出。"""
    cap = visual_verify.main(action="capture", root=EVIDENCE, case=case_id, question=question)
    if cap.get("exit_code") != 0:
        raise EnvironmentBlocked("post-action capture failed: %s" % cap.get("error"))
    visual_verify.main(action="prepare", root=EVIDENCE, case=case_id, question=question)
    rec = visual_verify.main(action="record", root=EVIDENCE, case=case_id,
                             verdict=verdict, note="by rpa-flow")
    rep = visual_verify.main(action="report", root=EVIDENCE, case=case_id)
    if rep.get("exit_code") != 0:
        raise EnvironmentBlocked("visual verification failed: %s" % rep.get("summary"))
    return rec


# ---- 可选：openKylin KYSDK 锁屏抑制（主动预防，需 KYSDK >= 1.2.0）----
# 头文件 libkylockscreen.h；库 libpowermanager.so；pkg-config kysdk-powermanagement。
# 仅 openKylin 可用，必须与解锁成对调用（详见 linux-session-health-check 的
# references/kysdk-lock-inhibit.md）。异常时降级为“仅靠门禁兜底”，不要让流程崩。
class KylinLockInhibit:
    def __init__(self, app_name, reason):
        self._flag = 0
        try:
            self._lib = ctypes.CDLL("libpowermanager.so")
            self._lib.kdk_set_inhibit_lockscreen.argtypes = [ctypes.c_char_p, ctypes.c_char_p]
            self._lib.kdk_set_inhibit_lockscreen.restype = ctypes.c_uint32
            self._lib.kdk_un_inhibit_lockscreen.argtypes = [ctypes.c_uint32]
            self._lib.kdk_un_inhibit_lockscreen.restype = ctypes.c_int
            self._app, self._reason = app_name.encode(), reason.encode()
        except OSError:
            self._lib = None

    def __enter__(self):
        if self._lib:
            self._flag = int(self._lib.kdk_set_inhibit_lockscreen(self._app, self._reason))
        return self

    def __exit__(self, *exc):
        if self._lib and self._flag > 0:
            self._lib.kdk_un_inhibit_lockscreen(ctypes.c_uint32(self._flag))


def main(case_id="CASE-001", question="操作结果是否符合预期？", verdict="yes",
         inhibit=False, **_kw):
    """AstronRPA Script.module 入口。"""
    preflight(live=True)
    inhibit_ctx = KylinLockInhibit("rpa-flow", "unattended task running") if inhibit else None
    if inhibit_ctx:
        inhibit_ctx.__enter__()
    try:
        g = gate()
        if g["verdict"] == "NEEDS_VISUAL":
            # 实际交付中由 Astron Agent 多模态判读后再次进入；此处不伪造结论
            return {"exit_code": 4, "need": "visual_lock_judgement", "shot": g["shot"]}
        return verify_after_action(case_id, question, verdict)
    finally:
        if inhibit_ctx:
            inhibit_ctx.__exit__(None, None, None)
```

编排建议：

- **预防 + 兜底并存**：长流程优先 KYSDK 抑制息屏（或系统电源策略），会话门禁
  仍必须保留——手动锁屏、VT 切换、会话被抢占它都拦得住；
- **注入通道**：Wayland 原生窗口用 ydotool（uinput 层，合成器无关）；只对
  X11 老窗口用 xdotool（且通常是 Xwayland `:1`）；通道以 `preflight()` 的
  实测推荐为准，不要按“装了 xdotool”想当然；
- **证据留存**：`/var/lib/rpa/evidence` 之类受控持久目录，设定保留周期与访问
  权限；截图含业务数据，分享/上传前脱敏。

## 4. 三个模板的边界（务必照实告知）

- 脚本为纯标准库（视觉回读/脱敏用到的 Pillow 在 openKylin 3.0 默认提供，
  其他系统按需安装 `python3-pil`）；
- 跨用户抓图/激活需要 root 或 polkit 授权（`org.freedesktop.login1.manage`）；
- `grim` 要求合成器支持 wlr-screencopy（wlcom/wlroots 系）；KWin/Mutter 走
  portal 或各自截图接口，需在目标机实测；
- 真机已验证：通道探测、会话门禁、grim 抓帧与视觉回读链路（openKylin 3.0 /
  kylin-wlcom）。真实注入、锁屏期基线、失活 activate 恢复、engine 内端到端、
  openKylin 2.0 与多架构，请在专用机回归后再用于生产。
