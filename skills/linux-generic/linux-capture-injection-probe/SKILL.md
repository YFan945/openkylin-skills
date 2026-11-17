---
name: linux-capture-injection-probe
description: Linux 桌面自动化开跑前的截图与输入注入通道探测。识别会话类型（X11/Wayland）与合成器（openKylin wlcom、KWin、Mutter、wlroots 系），检查 grim/scrot/xwd/portal 截图通道与 xdotool/wtype/ydotool 注入通道、/dev/uinput 权限与 ydotoold，输出 JSON 通道矩阵和推荐组合，并可 --probe-live 真实抓帧验证 wlr-screencopy。当需要在 openKylin/Wayland 无人值守环境选择截图或注入工具、排查 scrot/xdotool/pynput 失效、部署 AstronRPA Linux 执行端、确认 grim/wtype/ydotool 是否可用时使用。
metadata:
  openclaw:
    os: ["linux"]
    requires:
      bins: ["python3"]
x-astron-category: devops
x-astron-runtime: linux
---

# Linux 截图 / 注入通道探测

## 技能描述

Linux 桌面自动化的感知（截图）与注入（键鼠）通道随**会话类型和合成器**变化，
选错工具是 Wayland 无人值守场景最常见的"静默失败"来源：

- `scrot`、`xdotool`、pynput 只走 X11，纯 Wayland 会话下直接失败或全局事件无效；
- `grim` 依赖 wlr-screencopy，只在 wlroots 系合成器上可用（openKylin 2.0 UKUI
  的 Wayland 合成器 wlcom 基于 wlroots，适用）；KWin/Mutter 不支持；
- `wtype` 依赖 virtual-keyboard 协议，Mutter 不支持；`ydotool` 走
  `/dev/uinput`，合成器无关但需要守护进程与设备权限。

本技能用一个零第三方依赖脚本探测当前会话的环境、已安装命令、合成器进程、
uinput 权限与 XDG portal 可用性，输出 JSON 通道矩阵、推荐组合与风险警告，
并可真实抓一帧验证协议。它是 `linux-session-health-check` 与任何 RPA 流程的
前置能力，也直接服务于 AstronRPA engine 在 Linux 上的通道适配（engine 的
`System.screen_shot` Linux 分支是 scrot，`Gui.*` Linux 回退 pynput）。

## 使用场景

- 无人值守测试机/AstronRPA 执行端初始化：一次探测确认截图+注入组合
- 在 openKylin（wlcom）、Sway、KDE、GNOME 等不同桌面间迁移自动化脚本
- 排查"脚本没报错但截图是黑的/按键没反应"
- CI 测试机镜像验收：检查 grim/wtype/ydotool 等是否预装、权限是否就绪

## 执行流程

### 1. 静态探测

```bash
python3 scripts/probe_channels.py --json
```

报告结构（摘要）：

```json
{
  "schema": "channel-probe/v1",
  "environment": {"XDG_SESSION_TYPE": "wayland", "WAYLAND_DISPLAY": "wayland-0",
                  "XDG_CURRENT_DESKTOP": "UKUI", "XDG_RUNTIME_DIR": "/run/user/1000"},
  "compositor": {"detected": [{"comm": "kylin-wlcom",
                  "description": "kylin-wlcom (openKylin UKUI, wlroots-based wlcom)"}],
                  "_hint": "真机 comm 为 kylin-wlcom；wrapper 被截断为 kylin-wlcom-wra，不计入"},
  "commands": {"capture": {"grim": {"available": true, "version": "..."}, ...},
               "injection": {"ydotool": {...}, ...}},
  "uinput": {"device_exists": true, "writable": false, "ydotool_socket": ""},
  "portal": {"available": false},
  "recommendation": {"capture": ["grim (wlr-screencopy)"],
                     "injection": ["ydotool (需先启动 ydotoold 并配置 uinput 权限)"]},
  "warnings": ["..."]
}
```

### 2. 真实抓帧验证（推荐在目标机做一次）

```bash
python3 scripts/probe_channels.py --probe-live
```

`live.grim_capture` 给出 grim 实抓一帧的结果；锁屏期/协议不支持时此处为失败，
应按 `references/channel-matrix.md` 切换 portal 或合成器自有通道。

### 3. 按推荐组合编排后续流程

- X11 → 截图 `xwd+convert`（或 scrot），注入 `xdotool`；
- Wayland/wlcom 等 wlroots 系 → 截图 `grim`，键盘 `wtype`，跨合成器或鼠标用
  `ydotool`（先解决 ydotoold 与 uinput 权限）；
- 非 wlroots Wayland（KWin/Mutter）→ 合成器 DBus/portal 截图，`ydotool` 注入；
- 探测完成、通道选定后，关键操作前接 `linux-session-health-check` 门禁，
  操作后接 `linux-ui-visual-verify` 回读。

### 4. AstronRPA 中的用法

- 作为 Agent/CLI 前置步骤；也可经 `Script.module` 原子调用模块入口：

  ```python
  from probe_channels import main
  report = main(probe_live=True)   # 退出语义在 report["exit_code"]：0/4
  ```

- 在 AstronRPA Linux 执行端镜像构建时，用本探测做开机自检/镜像验收，避免
  engine 默认 scrot/pynput 通道在纯 Wayland 下静默失效；
- engine 各原子在 Linux 的通道依赖与替代方案见
  `references/channel-matrix.md` 与 `astron-rpa-linux-runbook` 技能。

## 输出与退出码

- stdout：JSON 通道矩阵（环境、合成器、命令可用性及版本、uinput、portal、
  live 实测、recommendation、warnings）；
- 退出码：0 至少存在一套可用截图通道；4 无可用截图通道或非图形/非 Linux 环境。
  注入通道缺失不置失败码，但在 warnings 中列出。

## 边界与注意事项

1. 脚本只做探测与只读操作，不安装软件、不改 udev 规则、不启动守护进程；
2. portal 版本探测只查询 D-Bus 属性，不发起截图（不触发授权弹窗）；
   `--probe-live` 仅测试 grim；
3. `/proc/*/comm` 合成器识别为启发式线索，最终协议支持以 `--probe-live`
   实测为准（检测到非 wlroots 系合成器且装了 grim 时会显式警告）；
4. uinput `writable=false` 时 ydotool 即使已安装也不能直接用，需配置输入组
   或 udev 规则并运行 ydotoold；具体权限方案随发行版不同，不在本技能中
   执行修改；
5. 命令版本字符串只取首行前 120 字符用于记录，不做版本号比较；
6. 参数以目标系统 `man 1 grim`、`man 1 wtype`、`man 1 ydotool`、
   `man 1 xdotool` 为准。

## 依赖技能

- `linux-session-health-check`：会话前台/锁屏门禁（本技能选通道，它做门禁）
- `linux-ui-visual-verify`：操作后回读验证
- `astron-rpa-linux-runbook`：engine 原子能力 Linux 分级与部署

运行时：`python3` 标准库；被探测命令均为可选，按探测结果安装。

## 参考资料

- [截图/注入通道矩阵与 engine 对照](references/channel-matrix.md)

外部权威依据：

- `grim(1)`：<https://man.archlinux.org/man/extra/grim/grim.1.en>
- `wtype`：<https://man.uex.se/1/wtype>
- `ydotool(1)`：<https://manpages.debian.org/experimental/ydotool/ydotool.1>
- KWin 协议支持边界：<https://bugs.kde.org/show_bug.cgi?id=518354>
- openKylin wlcom（wlroots）：<https://gitcode.com/openkylin>

## 兼容性

- 已在 **openKylin 3.0（huanghe）x86_64 / UKUI Wayland（kylin-wlcom）** 只读真机验证：tty 会话 exit 4、Wayland 会话 grim/ydotool 通道推荐与 `--probe-live` 抓帧均符合预期（2026-09-28，实测记录见 runbook 技能 `references/real-machine-verification.md`）；
- openKylin 2.0（x86_64 通道结论一致，待真机回归；ARM64/RISC-V/LoongArch 同等待回归）；
  其他 systemd/X11/Wayland Linux 发行版
