# Linux 桌面自动化截图 / 注入通道矩阵

无人值守桌面自动化（含 AstronRPA Python engine）在 Linux 上的感知与注入通道
高度依赖**会话类型（X11 / Wayland）与合成器**。本文给出通道对照、选型规则与
官方依据；具体机器以 `scripts/probe_channels.py` 的探测结果为准。

## 1. 截图通道

| 通道 | 协议/机制 | 适用会话与合成器 | 无人值守注意 |
|------|-----------|------------------|--------------|
| `xwd -root` | X11 root 窗口转储 | 仅 X11（含 XWayland 下的 X 客户端，但拿不到 Wayland 原生桌面） | 需 `DISPLAY` 与 X 授权；配 ImageMagick `convert` 转 PNG |
| `scrot` | Xlib（X11） | 仅 X11 | **AstronRPA `System.screen_shot` 的 Linux 分支即用 scrot**；纯 Wayland 会话失败 |
| `grim` | wlr-screencopy-unstable-v1（wlroots） | wlroots 系：openKylin **wlcom**、Sway、Hyprland、Wayfire、labwc、River、Weston（部分） | 锁屏期可能被合成器拒绝（结论为"拿不到画面"，不是锁屏）；需会话属主身份与 `XDG_RUNTIME_DIR`/`WAYLAND_DISPLAY` |
| `spectacle` / `org.kde.KWin.ScreenShot2` | KWin 私有 DBus | 仅 KWin（KDE Plasma） | 受限接口；KWin **不实现** wlr-screencopy，grim 报 "compositor doesn't support wlr-screencopy-unstable-v1" |
| GNOME 截图 / `org.gnome.Shell.Screenshot` | Mutter 私有 DBus | 仅 GNOME Shell | 同非 wlroots |
| XDG Desktop Portal `org.freedesktop.portal.Screenshot/ScreenCast` | 门户 + PipeWire（ScreenCast） | 跨合成器（Mutter/KWin；wlroots 需 xdg-desktop-portal-wlr） | **可能弹授权框**，无人值守需预置允许/隐式授权；ScreenCast 链路重，周期截图偏重 |

官方依据：

- grim：<https://man.archlinux.org/man/extra/grim/grim.1.en>（依赖 compositor 端 screencopy 支持）
- xwd：<https://manpages.ubuntu.com/manpages/jammy/en/man1/xwd.1.html>
- KWin 不支持 wlr-screencopy/virtual-pointer：KDE bug 518354
  <https://bugs.kde.org/show_bug.cgi?id=518354>
- KWin 原生截图接口 `org.kde.KWin.ScreenShot2`：KDE bug 522538
  <https://bugs.kde.org/show_bug.cgi?id=522538>
- openKylin wlcom 基于 wlroots：<https://gitcode.com/openkylin>（kylin-wayland-compositor 项目说明）

## 2. 输入注入通道

| 通道 | 层级/协议 | 适用范围 | 代价与注意 |
|------|-----------|----------|------------|
| `xdotool` | X11（XTest/Xlib） | 仅 X11 | Wayland 全局按键失效；对 XWayland 窗口部分有效 |
| `wtype` | virtual-keyboard-unstable-v1（+ 可选 pointer） | 实现该协议的 Wayland 合成器（wlroots 系多数支持；Mutter 不支持；KWin 支持情况随版本变化） | 无需守护进程；Unicode/CJK 经 xkbcommon；需要焦点窗口，无焦点管理 |
| `ydotool` + `ydotoold` | 内核 `/dev/uinput` 虚拟设备 | **与合成器无关**：Wayland/X11/TTY 均可 | 需常驻 ydotoold 与 uinput 权限（输入组或 udev 规则）；无焦点感知，事件发给当前焦点；**会话失活时同样受 logind revoke 影响**，须先做会话健康门禁 |
| `dotool` | uinput（自带守护） | 合成器无关 | 与 ydotool 类似的权限模型 |
| XDG portal RemoteDesktop + libei | 门户模拟输入 | 支持 libei/RemoteDesktop 的合成器（GNOME 较新版本；wlroots/KWin 进度不一） | 通常伴随一次门户授权，无人值守预置较复杂 |
| AstronRPA `Gui.*` | Win32 API（Windows）；Linux 回退 **pynput**（X11/Xlib） | Windows 全量；Linux 仅 X11 链路 | 纯 Wayland 会话不可用；需经 wtype/ydotool 或在 X11 会话运行 |

官方依据：

- wtype（virtual-keyboard Wayland 协议）：<https://man.uex.se/1/wtype>
- ydotool(1)（`/dev/uinput`，必须运行 ydotoold(8)）：
  <https://manpages.debian.org/experimental/ydotool/ydotool.1>
- ydotool 在 libinput/uinput 层工作、X 与 Wayland 通用（KDE 讨论存档）：
  <https://www.mail-archive.com/kde-bugs-dist@kde.org/msg118878.html>

## 3. 选型规则（快速决策）

| 环境 | 截图 | 键盘/鼠标注入 |
|------|------|----------------|
| X11 | `xwd`+`convert`（或 scrot） | `xdotool` |
| Wayland + openKylin wlcom / wlroots 系 | `grim`（首选，先 `--probe-live` 实测） | 键盘 `wtype`；跨合成器/鼠标/TTY 用 `ydotool` |
| Wayland + KWin | `org.kde.KWin.ScreenShot2`/spectacle 或 portal | `ydotool`；wtype 视版本实测 |
| Wayland + Mutter（GNOME） | portal / GNOME 截图 DBus | `ydotool`；libei 视版本 |
| 合成器未知 | `probe_channels.py --probe-live` 实测 grim；失败转 portal 并评估授权 | 优先 `ydotool`（合成器无关） |

## 4. 与 AstronRPA engine 的对应（源码版本：iflytek/astron-rpa 主分支）

| RPA 原子 | engine 实现 | Linux 现状 |
|----------|-------------|------------|
| `System.screen_shot` | `astronverse-system` 的 screenshot_core | Win32 用 pyautogui；Linux 分支执行 `scrot -z`（X11 通道，纯 Wayland 失效） |
| `Gui.keyboard` / `Gui.mouse` 等 | `astronverse-input` | Win32 API 为主；非 Windows 回退 pynput（X11） |
| `CV.is_image_exist` / `CV.cv_click` 等 | `astronverse-vision` | OpenCV + Pillow + NumPy，纯跨平台；**只要给得了截图即可在 Linux 使用** |
| `System.run_command` | `astronverse-system` process_core | 有 `ProcessCoreLinux`，subprocess/psutil，跨平台 |
| `Script.module` | `astronverse-script` | importlib 加载外部模块、调用 `main(**kwargs)`，纯 Python 跨平台 |

工程含义：在 openKylin Wayland 上，用 `System.run_command`/`Script.module` 走
grim 拿图，再交给 `CV.*` 或多模态 Agent，是当前最稳的原生 RPA 组合；注入优先
ydotool（合成器无关），且每次关键操作前先过 `linux-session-health-check` 门禁。

> 证据边界：上表 engine 行为来自对 astron-rpa 主分支源码的静态阅读与组件级
> 扫描，未在 openKylin 真机对全部原子动态验证；实际版本以仓库代码与目标机实测
> 为准。

## 5. 真机实测记录（openKylin 3.0 / UKUI Wayland / kylin-wlcom，2026-09-28）

在一台 openKylin 3.0（huanghe）x86_64、UKUI Wayland 登录会话上做的只读
实测（完整记录见 `astron-rpa-linux-runbook` 技能
`references/real-machine-verification.md`）：

| 事实 | 实测结果 |
|------|----------|
| 合成器进程名 | comm 为 **`kylin-wlcom`**（参数 `kylin-wlcom -s ukui-session`），另有被内核截断为 `kylin-wlcom-wra` 的 wrapper 与 rootless `Xwayland`（`:1`）；探测脚本据此做精确名 + 15 字符截断前缀匹配 |
| grim | 已安装且 `--probe-live` 实抓成功（1280×1024 PNG），socket `wayland-0` 位于 `/run/user/<uid>/` |
| scrot（engine 现状通道） | 纯 Wayland 环境下 exit 1：`scrot: Can't open X display. It *is* running, yeah? [NULL]`，无文件产生——证实 `System.screen_shot` Linux 分支在该会话不可用 |
| xdotool | 二进制存在；`DISPLAY=:0` 报 Can't open display；`DISPLAY=:1`（Xwayland）查询成功。**只能经 Xwayland 操作 X11 窗口，不能驱动 Wayland 原生界面** |
| ydotool | 已装；`/dev/uinput` 当前用户可写，`ydotoold` 运行中，socket 为 `$XDG_RUNTIME_DIR/.ydotool_socket`，探测判定"daemon 与权限就绪"（未实际注入） |
| wtype | 未安装（该镜像默认通道是 ydotool） |
| ScreenCast portal | 精简系统未提供 `org.freedesktop.portal.ScreenCast`；grim 主通道不受影响 |
| tty/SSH 会话 | 无图形环境变量时探测 exit 4 且不给出任何推荐，避免误判 |

工程提示：openKylin 的 UKUI Wayland 默认就带 rootless Xwayland，`xdotool`
对老 X11 应用可能"看起来能用"，但对 Wayland 原生窗口无效——通道探测只把它
列在 X11 条件下，不要因为二进制存在就当作全局注入通道。
