---
name: linux-session-health-check
description: 无人值守/远程自动化测试在 Linux 图形会话上的健康前置门禁。用 loginctl 读 Active/State/LockedHint/Type/Class，会话失活（注入事件被 logind 暂停或撤销）时用 loginctl activate 恢复；锁屏以截图画面为 ground truth，截图优先交多模态 Agent 判读，可选 grim（Wayland/wlroots，含 openKylin UKUI 的 wlcom）或 xwd（X11）与 dHash/RPA CV 旁路。当提到无人值守测试前置检查、判断是否锁屏、LockedHint 不准、注入事件/热键无响应、会话不在前台、VT 切换后恢复、headless 桌面自动化、AstronRPA 操作前环境门禁、loginctl activate 时使用。
metadata:
  openclaw:
    os: ["linux"]
    requires:
      bins: ["loginctl", "python3"]
x-astron-category: devops
x-astron-runtime: linux
---

# Linux 无人值守会话健康检查

## 技能描述

在无人值守测试、远程输入注入、桌面 RPA（含 AstronRPA）场景下，**在执行关键操作之前先确认目标图形会话处于"前台、未锁屏、输入通路可用"的健康状态**，异常时按预案恢复。

核心结论：

1. `loginctl` 的 `Active` / `LockedHint` **不足以单独判定锁屏**：`LockedHint` 只是桌面程序通过 `SetLockedHint()` 主动上报的提示，部分桌面环境的空闲自动锁屏不上报或不及时更新，`LockedHint=no` 不能排除已锁屏；
2. 会话不在前台时，logind 会暂停/撤销其输入设备访问（会话控制器收到 `PauseDevice`，直接打开的 evdev 描述符被 revoke），**注入事件被丢弃**——无论注入方是自写 evdev/uinput 程序、ydotool，还是 AstronRPA engine 的 `Gui.*` 原子（Linux 下经 pynput）；恢复需 `loginctl activate <session>`，且注入方失活前打开的设备描述符**必须重新打开**；
3. **可靠的 ground truth 是屏幕画面本身**：截图后默认交由多模态 Agent 判读是否锁屏界面；也提供 dHash 基线比对与 RPA 原生 `CV.is_image_exist` 两种自动化旁路；
4. 给出 **check → 判别 → 恢复** 的完整流程、命令序列、输出判读与退出码，不绑定任何特定桌面项目，适用于任何跑无人值守测试/远程注入的 Linux 桌面（Wayland 或 X11）。openKylin 2.0 UKUI 的 Wayland 合成器为 wlcom（基于 wlroots），grim 通道适用。

## 使用场景

- 无人值守 UI 自动化、真机回归测试开跑前的环境自检（作为流水线门禁）
- AstronRPA 流程开始/关键步骤前，确认桌面会话可操作
- evdev/uinput/ydotool/pynput 远程注入，热键或键鼠事件偶发"消失"时的排查与恢复
- VT 切换、自动锁屏、显示器休眠后，确认会话仍在前台、是否已锁屏
- 定时巡检一批真机桌面的会话健康度

不适用：纯 ssh/tty/远程桌面协议会话（`Remote=yes`、无本地 seat，见"边界与异常"）。

## 判定模型

| 状态 | 判据 | 默认动作 | 退出码 |
|------|------|----------|--------|
| `HEALTHY` | 会话 `Active=yes`，画面判读为桌面（非锁屏） | 放行后续操作 | 0 |
| `INACTIVE` | 会话存在但 `Active=no`（被切到后台/VT 已切换） | 只读模式仅报告；`--recover` 时执行 `loginctl activate` | 2 |
| `LOCKED` | 会话在前台，画面判读为锁屏界面 | 仅报告并中止；`--unlock`（dhash 模式）尝试 `loginctl unlock-session` | 1 |
| `RECOVERED` | 曾失活，经恢复并复检健康 | 放行 | 3 |
| `NEEDS_VISUAL` | 已确认在前台且截图成功，等待视觉判读 | **不放行**，调用方读图后再决策（脚本退出码 4） | 4 |
| `UNKNOWN` | 无法截图、远程会话、环境缺失等 | 不放行，按输出 `note` 排查（退出码 4） | 4 |

## 与 AstronRPA 原生引擎的关系

本技能主脚本 `scripts/session_guard.py` 零第三方依赖（仅标准库），有两种等价用法：

1. **Agent/CLI 编排**：按下文命令行调用，读 JSON 与截图路径；
2. **RPA 原生形态**：AstronRPA「Script.module 运行 Python 模块」原子（`Script.module`）通过 importlib 加载外部模块并调用其 `main(**kwargs)`。本脚本模块级即提供 `main()`：

   ```python
   # 在 AstronRPA 流程的 Script.module 原子中填写模块路径与入参
   from session_guard import main
   result = main(recover=True, lock_mode="agent")
   # result: dict，键 verdict/exit_code/session/active/shot/note ...
   ```

   典型工作流编排：`System.run_command` 或 `Script.module(session_guard)` 前置门禁 → Agent 多模态节点读取 `shot` 截图判读锁屏 → `Gui.*`/`CV.*` 等业务原子执行 → 用 `linux-ui-visual-verify` 技能回读验证。

> 背景：AstronRPA engine 的 `System.screen_shot` 在 Linux 分支调用 `scrot`，`Gui.*` 键鼠在 Linux 回退 `pynput`，两者均依赖 X11；在 openKylin 等纯 Wayland 会话中，截图应换 grim、注入需 wtype/ydotool，且两者都受会话 Active 状态影响。通道选型见配套技能 `linux-capture-injection-probe`，引擎能力边界见 `astron-rpa-linux-runbook`。

## 前置条件与依赖

- systemd-logind（提供 `loginctl`，主流发行版默认）
- `python3`（标准库，无第三方包）
- 截图工具（按会话 `Type` 二选一，用 `linux-capture-injection-probe` 先探测）：
  - **Wayland（wlroots 系，含 openKylin wlcom/Sway/Hyprland）**：`grim`；
  - **X11**：`xwd`（x11-apps）+ ImageMagick（`convert`）。
  - KWin/Mutter 等非 wlroots 合成器不支持 wlr-screencopy，grim 会报 "compositor doesn't support wlr-screencopy-unstable-v1"，需走合成器自有截图通道或 XDG portal。
- 跨用户/远程执行截图时：需要取得目标会话的 `XDG_RUNTIME_DIR`、`WAYLAND_DISPLAY`/`DISPLAY`；以 root 运行时脚本自动以 `runuser -u <用户>` 降权截图；激活**他人**会话属 logind 特权操作，需要 root 或 polkit 授权（动作 `org.freedesktop.login1.manage`）。
- **从 SSH 等无显示会话运行时**：脚本可经 loginctl 枚举自动定位 seat 上的图形会话（已在 openKylin 3.0 真机验证），但会话 leader 的 `/proc/<pid>/environ` 在默认 ptrace 限制下可能不可读，此时需在调用前**显式导出** `XDG_RUNTIME_DIR`（通常 `/run/user/<uid>`）与 `WAYLAND_DISPLAY`（如 `wayland-0`，以 `/run/user/<uid>/` 下实际 socket 名为准）。
- 可选自动化旁路：dHash 需 `python3-pil` 与基线图（见 references）；RPA CV 旁路需 AstronRPA 环境（引擎自带 opencv-python，不算本技能引入的依赖）。

## 执行流程

### 1. 定位目标图形会话

调用方本身就在目标图形会话里时，脚本优先尝试特殊会话 ID `self`；在会话外（ssh、root 的 cron/systemd 服务）时枚举会话，筛选 `Type=wayland|x11`、`Class=user`、`Seat` 非空、`Remote=no`。多个候选时必须显式 `--session`，不猜。

等价手工命令：

```bash
loginctl list-sessions --no-legend
loginctl show-session "$sid" \
  -p Name -p Type -p Class -p State -p Active -p LockedHint \
  -p Remote -p Seat -p VTNr -p Leader
# seat 前台会话旁证：同 seat 上前台为 greeter/lock-screen 类会话是锁屏强旁证
loginctl show-seat seat0 -p ActiveSession --value
```

### 2. 一键门禁（默认 agent 判读模式）

```bash
# 只读检查：会话失活不恢复；截图保留在临时证据目录，等待视觉判读
python3 scripts/session_guard.py --json

# 失活时自动 loginctl activate 恢复到前台，再截图
python3 scripts/session_guard.py --json --recover

# 外部调用：指定会话/用户/证据目录
python3 scripts/session_guard.py -s 3 -u tester --recover \
  --evidence-dir /var/cache/session-guard --json
```

输出（JSON）：

```json
{
  "verdict": "NEEDS_VISUAL", "exit_code": 4, "session": "3", "name": "tester",
  "type": "wayland", "class": "user", "state": "active", "active": "yes",
  "locked_hint": "no", "remote": "no", "seat": "seat0",
  "recovered": false, "lock_mode": "agent",
  "shot": "/tmp/shc-evidence-xxxx/shot-1.png",
  "d_locked": "", "d_unlocked": "", "std": "",
  "note": "请读取 shot 指向的截图判读是否为锁屏界面：锁屏→按 LOCKED(1)处置，桌面→按 HEALTHY(0)放行。截图失败不等于锁屏。"
}
```

非 JSON 模式输出单行 `KEY=VALUE`，便于 shell 编排。

### 3. 视觉判读（默认主路径）

1. 脚本返回 `NEEDS_VISUAL` 时，**门禁不放行**；
2. Agent 读取 `shot` 路径的图片，回答：这是锁屏/迎宾界面，还是正常桌面？
3. 桌面 → 视为 `HEALTHY`（退出码 0 语义）继续后续自动化；
4. 锁屏 → 按 `LOCKED`（退出码 1 语义）处置（见步骤 6）；
5. 画面无法判断 → `UNKNOWN`，补拍或人工介入。**grim 失败（合成器锁屏期禁止抓屏、协议不支持）一律是 UNKNOWN，不能猜成锁屏。**

RPA 自动化旁路（无需多模态模型）：在 AstronRPA 中用 `System.screen_shot`（X11）或对 grim 截图文件使用 `CV.is_image_exist` 原子，与 `assets/` 中预置的锁屏模板做模板匹配；模板需在目标桌面采集（见 assets 目录说明，仓库不提交真实截图）。

### 4. 会话失活 → 恢复到前台

`Active=no` 时传 `--recover`（或 RPA 入参 `recover=True`），脚本执行：

```bash
loginctl activate "$sid"      # 轮询等待 Active=yes，默认超时 10s
```

机制（解释为什么注入会"失灵"）：会话切后台时 logind 先发 `PauseDevice`（早于 `Active` 属性变化），非 active 期间设备不会 resume；直接打开的 evdev 描述符会被 revoke，**永久失效、不可恢复**。因此恢复后：注入程序若长期持有失活前打开的 `/dev/input/event*` 或 uinput 描述符，**必须关闭重开**再重放；恢复后脚本自动重新截图复检，不能假设"activate 成功 = 一切正常"。

### 5. 可选：dHash 全自动旁路（无多模态模型时）

```bash
# 一次性采集基线（人工配合，每个桌面环境各采一次）
bash references/capture-baseline.sh unlocked day1
bash references/capture-baseline.sh locked manual1

# 门禁直接输出 HEALTHY/LOCKED（需要 python3-pil）
python3 scripts/session_guard.py --lock-mode dhash \
  --baseline-dir baselines/ --max-locked-dist 12 --margin 8
```

判据：对截图与两组基线计算 64-bit dHash 汉明距离 `d_locked`/`d_unlocked`，`d_locked ≤ 阈值` 且 `d_locked + margin ≤ d_unlocked` 判 `LOCKED`，反之为 `UNLOCKED`，模糊为 `UNKNOWN`。换壁纸/主题/锁屏样式/分辨率后须重采重校准。纯 bash + Python 的参考实现见 `references/session-health-check.sh`。

### 6. 锁屏处置（默认不自动解锁）

- 默认只报告并中止；
- dHash 模式加 `--unlock` 时先尝试 `loginctl unlock-session "$sid"`。该命令只是发出 D-Bus `Unlock()` 信号，**锁屏程序是否响应由桌面环境决定**，很多锁屏程序忽略它；
- 不响应时：由注入链路自行输入口令（口令不得落盘/写入本技能与日志，经环境变量或密钥设施传入），或在测试机策略上关闭空闲自动锁屏；解锁后重新截图复检。

### 7. 可选：任务期主动禁止锁屏（openKylin 官方接口，预防优于恢复）

openKylin KYSDK 电源管理库提供官方的锁屏抑制接口
`kdk_set_inhibit_lockscreen(appName, reason)` / `kdk_un_inhibit_lockscreen(flag)`
（`libkylockscreen.h`，`libpowermanager.so`，pkg-config `kysdk-powermanagement`，
KYSDK ≥ 1.2.0）。无人值守 runner 可在任务开始时申请抑制、在退出路径（含
异常）释放，配合会话门禁形成"预防 + 兜底"。接口细节、最小示例与边界见
[references/kysdk-lock-inhibit.md](references/kysdk-lock-inhibit.md)。
该手段为 openKylin 专有；不抑制手动锁屏/VT 切换，门禁仍不可省。

## 依赖技能

- `linux-capture-injection-probe`：开跑前探测 grim/xwd/wtype/ydotool 等通道实际可用性；
- `linux-ui-visual-verify`：业务操作后的屏幕回读断言；
- `astron-rpa-linux-runbook`：AstronRPA 在 openKylin 上的部署与原子能力 Linux 边界。

运行时系统组件：`systemd-logind`/`loginctl`、`grim`（Wayland）或 `xwd`+ImageMagick（X11）、`python3`、`runuser`（跨用户时）。

## 输出产物

1. 结构化结论：JSON（`--json`）或单行 `KEY=VALUE`，含 verdict、会话属性、截图路径、dHash 距离（可选）、note；
2. 退出码：0 `HEALTHY` / 1 `LOCKED` / 2 `INACTIVE` / 3 `RECOVERED` / 4 `UNKNOWN`（含 `NEEDS_VISUAL`）；
3. 截图：agent 模式保留在证据目录（默认 `/tmp/shc-evidence-*`，`--evidence-dir` 可指定）；dhash 模式默认清理，`--keep-shot` 保留。

## 边界与注意事项

1. **默认只读**：不带 `--recover`/`--unlock` 时不做任何写操作；
2. **远程会话不适用**：`Remote=yes`（ssh/VNC/RDP）无本地 seat，grim 截的是本地输出，activate 语义不同；直接返回 `UNKNOWN`；
3. **无 seat 的图形进程**（cron、容器、`Class=unspecified`）无法用本流程恢复，自动化代理应以登录会话中的 systemd 用户服务方式部署；
4. **截图失败 ≠ 锁屏**：协议不支持、锁屏期禁止抓屏、环境变量缺失、权限不足一律 `UNKNOWN`，禁止猜测；
5. **不要信任单一信号**：`LockedHint=yes` 是快速线索，最终以画面为准；`Active=no` 时不必截图即可判 `INACTIVE`；
6. **Wayland 合成器差异**：grim 仅适用于支持 wlr-screencopy 的合成器（openKylin wlcom 基于 wlroots，适用）；KWin/Mutter 走各自通道；
7. **最小权限**：仅在恢复他人会话时用 root/polkit；截图始终以会话属主身份执行；口令不得写入仓库、脚本、日志；
8. 命令参数以目标系统 `man loginctl`、`man 1 grim`、`man 1 xwd` 为准；脚本只解析 `show-session` 的属性输出，不解析人类表格列。

## 参考资料

- [命令对照与输出判读表](references/command-reference.md)
- 截图/注入通道矩阵与合成器选型：配套技能 `linux-capture-injection-probe`（独立安装）
- [纯 bash 参考实现](references/session-health-check.sh)
- [dHash 锁屏比对脚本](references/lockscreen_match.py)、[基线采集脚本](references/capture-baseline.sh)
- [openKylin KYSDK 禁止锁屏接口（可选预防手段）](references/kysdk-lock-inhibit.md)
- 本套件的真机只读验证记录（openKylin 3.0 / kylin-wlcom）：见 `astron-rpa-linux-runbook` 技能的 `references/real-machine-verification.md`

外部权威依据：

- `loginctl(1)`：<https://www.freedesktop.org/software/systemd/man/loginctl.html>
- logind D-Bus 接口 `org.freedesktop.login1(5)`：<https://www.freedesktop.org/software/systemd/man/org.freedesktop.login1.html>
- 桌面环境集成（提示由桌面侧上报）：<https://systemd.io/WRITING_DESKTOP_ENVIRONMENTS/>
- `grim(1)`：<https://man.archlinux.org/man/extra/grim/grim.1.en>
- `xwd(1)`：<https://manpages.ubuntu.com/manpages/jammy/en/man1/xwd.1.html>
- logind 设备管理（失活 revoke evdev）：<https://lists.freedesktop.org/archives/systemd-devel/2013-September/013258.html>
- openKylin wlcom 合成器（基于 wlroots）：<https://gitcode.com/openkylin>（kylin-wayland-compositor 项目说明）

## 兼容性

- 已在 **openKylin 3.0（huanghe）x86_64 / UKUI Wayland（kylin-wlcom）** 完成只读真机验证（grim 抓帧、会话自动发现、NEEDS_VISUAL 门禁、SSH 环境接入，2026-09-28；详见 runbook 技能的真机验证记录）；
- openKylin 2.0（x86_64；UKUI Wayland/wlcom 与 X11 会话同样适用，待真机回归；ARM64/RISC-V/LoongArch 同等待回归）
- 其他带 systemd-logind 的 Linux 发行版（Wayland 合成器需支持 wlr-screencopy，或改用 X11/portal 通道）
