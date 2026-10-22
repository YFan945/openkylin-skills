# 命令对照与输出判读表

本文件是 `linux-session-health-check` 技能的参考手册，同时适用于主实现
`scripts/session_guard.py`（Python 双入口）与纯 bash 参考实现
`references/session-health-check.sh`。命令参数依据见文末"依据来源"，在目标
机器上以 `man` 输出为最终准绳。

## 1. 会话属性字段（`loginctl show-session`）

查询命令：

```bash
loginctl show-session <ID> \
  -p Id -p Name -p Type -p Class -p State -p Active \
  -p LockedHint -p Remote -p Seat -p VTNr -p Display -p Leader
```

只取某个属性的值（脚本解析用，避免解析人类表格）：

```bash
loginctl show-session <ID> -p Active --value
```

| 字段 | 取值 | 含义 | 在本技能中的可信度/用途 |
|------|------|------|--------------------------|
| `Id` | 数字字符串 | 会话 ID | 后续 `activate`、`unlock-session` 的目标 |
| `Name` | 用户名 | 会话属主 | 跨用户时 `runuser -u` 降权截图 |
| `Type` | `unspecified`/`tty`/`x11`/`mir`/`wayland` | 会话类型 | 决定截图通道：wayland→grim，x11→xwd |
| `Class` | `user`/`greeter`/`lock-screen` | 会话类别 | 目标应为 `user`；seat 前台出现 `greeter`/`lock-screen` 是锁屏或登录界面的强旁证 |
| `State` | `online`/`active`/`closing` | 会话状态 | 与 `Active` 互证 |
| `Active` | `yes`/`no` | 是否在所属 seat 前台 | **可信**。`no` 时输入设备被暂停/撤销，注入落空，先恢复再谈别的 |
| `LockedHint` | `yes`/`no` | 桌面程序通过 `SetLockedHint()` 自报的锁屏提示 | **不可单独信任**。部分桌面空闲锁屏不上报或更新滞后；只有正向线索价值，最终以截图为准 |
| `Remote` | `yes`/`no` | 是否远程会话 | `yes` 时本流程不适用，直接 `UNKNOWN` |
| `Seat` | 如 `seat0` | 所属 seat | 无 seat 不可激活；用于查 `ActiveSession` |
| `VTNr` | 数字 | 所在虚拟终端号 | `activate` 本质是切回该 VT |
| `Display` | X11 显示名 | 图形会话显示名 | 辅助定位 `DISPLAY` |
| `Leader` | PID | 注册会话的进程 PID | 从 `/proc/<pid>/environ` 取 `WAYLAND_DISPLAY` 等（需要同用户或 root） |

特殊会话 ID：

- `self`：`loginctl` 调用进程自己所属的会话（脚本在目标会话内运行时使用）。
- 注意：`loginctl list-sessions` 的输出列随 systemd 版本变化，**不要**按列位置解析；枚举后一律用 `show-session -p ... --value` 取属性。

## 2. seat 前台会话

```bash
loginctl show-seat seat0 -p ActiveSession --value
# 输出形如：
# 3 /org/freedesktop/login1/session/_3
as=$(loginctl show-seat seat0 -p ActiveSession --value | awk '{print $1}')
[ -n "$as" ] && loginctl show-session "$as" -p Class -p Active -p Type
```

判读：

- 前台会话 ID == 目标会话 ID 且 `Class=user`：目标会话在前台；
- 前台会话 `Class=greeter` 或 `lock-screen`：seat 当前停在登录/锁屏界面；
- 前台是其他用户会话：目标会话已被切走，需要 `activate`。

## 3. 控制命令

| 命令 | 作用 | 关键注意点 | 权限 |
|------|------|------------|------|
| `loginctl list-sessions --no-legend` | 列出全部会话 | 仅用于发现 ID，不按列解析 | 普通用户 |
| `loginctl show-session <ID> -p K --value` | 读可机读属性 | `-p` 可重复；`--value` 只打印值 | 普通用户 |
| `loginctl show-seat <seat> -p ActiveSession --value` | 查 seat 前台会话 | 用于锁屏/迎宾会话旁证 | 普通用户 |
| `loginctl activate <ID>` | 会话切到前台（切 VT、resume 设备） | 加超时轮询 `Active=yes`；不保证图形服务已完成重绘，随后复检 | 自己的会话通常可直接调用；激活他人会话受 polkit `org.freedesktop.login1.manage` 管控 |
| `loginctl unlock-session <ID>` | 发出 D-Bus `Unlock()` 信号 | **只是请求**，锁屏程序不响应就无效；不能作为可靠解锁手段 | 同上 |
| `loginctl lock-session <ID>` | 请求锁屏 | 采集锁屏基线时可用来触发锁屏（同样取决于桌面是否响应） | 同上 |

## 4. 截图命令

### Wayland：grim

```bash
# 基本用法：输出 PNG 到文件
env XDG_RUNTIME_DIR=/run/user/<uid> WAYLAND_DISPLAY=wayland-0 \
  grim -t png /tmp/shot.png

# 指定输出（多显示器）
grim -o DP-1 -t png /tmp/shot.png

# 输出到 stdout（管道场景）
grim -t ppm - | ...
```

- grim 要求合成器支持 **screencopy 协议**（wlroots 系）；xdg-output 为可选增强。
- 不以会话属主身份运行时需降权：`runuser -u <user> -- env XDG_RUNTIME_DIR=... WAYLAND_DISPLAY=... grim ...`。
- `WAYLAND_DISPLAY` 的实际值以会话进程环境为准（不一定是 `wayland-0`）；`XDG_RUNTIME_DIR` 通常是 `/run/user/<uid>`。
- 锁屏期间部分合成器拒绝抓屏，grim 非零退出 → 判 `UNKNOWN`，不能推断为锁屏。
- 不支持 screencopy 的合成器（部分 GNOME/KDE 环境）改用各自截图通道（如 `gnome-screenshot`、`spectacle`，参数以本机 `man` 为准），或走 xdg-desktop-portal ScreenCast；判别逻辑不变。

### X11：xwd + ImageMagick

```bash
# root 窗口（整屏）转储并转成 PNG
xwd -root -silent -display :0 | convert xwd:- /tmp/shot.png

# 等价的两步写法
xwd -root -silent -display :0 -out /tmp/shot.xwd
convert /tmp/shot.xwd /tmp/shot.png
```

- `-root`：直接抓根窗口，无需点选；`-silent`：不响铃；`-out`：输出文件（缺省为 stdout）。
- 需要 `DISPLAY` 与 X 授权（会话属主的 `XAUTHORITY`，通常位于其家目录；同样建议以会话属主身份运行）。

## 5. 图像比对

```bash
python3 lockscreen_match.py \
  --shot /tmp/shot.png \
  --baselines /path/to/baselines \
  --max-locked-dist 12 \
  --margin 8
```

| 输出 | 含义 | 退出码 |
|------|------|--------|
| `UNLOCKED d_locked=.. d_unlocked=.. std=..` | 更接近桌面基线 | 0 |
| `LOCKED d_locked=.. d_unlocked=.. std=..` | 满足锁屏阈值与间隔 | 1 |
| `UNKNOWN reason=..` | 无基线/缺 Pillow/距离模糊 | 4 |

基线目录文件约定：`locked_*.png`、`unlocked_*.png`（由 `capture-baseline.sh` 生成）。

不装 Pillow 时的替代（ImageMagick，需自行固定阈值）：

```bash
# 逐张算 NCC/PHASH 相似度（具体 -metric 支持以本机 ImageMagick 版本为准）
compare -metric ncc /tmp/shot.png baselines/locked_manual1.png null:
```

## 6. 环境变量速查

| 变量 | 作用 | 获取方式 |
|------|------|----------|
| `XDG_RUNTIME_DIR` | 用户运行时目录（Wayland socket 位置） | 通常 `/run/user/<uid>`，以会话环境为准 |
| `WAYLAND_DISPLAY` | Wayland 显示名 | `/proc/<Leader>/environ`，或会话内 `echo $WAYLAND_DISPLAY` |
| `DISPLAY` | X11 显示名 | 同上 |
| `XAUTHORITY` | X11 授权文件 | 会话环境，缺省为家目录 `.Xauthority` |

## 7. 典型输出样例（值均为示意）

健康：

```text
verdict=HEALTHY session=3 type=wayland class=user state=active active=yes locked_hint=no remote=no seat=seat0 d_locked=33 d_unlocked=4 std=28.1 shot=/tmp/shc-a1b2/shot.png note=
```

失活（未加 `--recover`，退出码 2）：

```text
verdict=INACTIVE session=3 type=wayland class=user state=online active=no locked_hint=no remote=no seat=seat0 d_locked= d_unlocked= std= shot= note=foreground session=5 class=greeter
```

锁屏（退出码 1；注意 `locked_hint` 仍为 no，正是本技能要解决的问题）：

```text
verdict=LOCKED session=3 type=wayland class=user state=active active=yes locked_hint=no remote=no seat=seat0 d_locked=5 d_unlocked=33 std=11.8 shot=/tmp/shc-c3d4/shot.png note=
```

无法判定（退出码 4）：

```text
verdict=UNKNOWN session=3 type=wayland class=user state=active active=yes locked_hint=no remote=no seat=seat0 d_locked= d_unlocked= std= shot= note=grim 截图失败（screencopy 被拒绝或环境不正确），不能推断锁屏
```

待视觉判读（agent 模式默认，退出码 4，门禁不放行；调用方读取 shot 图片判读）：

```text
verdict=NEEDS_VISUAL session=3 type=wayland class=user state=active active=yes locked_hint=no remote=no seat=seat0 recovered=false lock_mode=agent shot=/tmp/shc-evidence-a1b2/shot-1.png note=请读取 shot 指向的截图判读是否为锁屏界面
```

## 8. 为什么事件会"被吞"——机制依据

- logind 给每个会话维护设备访问控制：会话在前台时允许访问 DRM/输入设备，切到后台时通过 udev ACL 回收权限，并对 evdev 文件描述符执行 revoke。logind 设备管理补丁原文："Revoke access on evdev file-descriptors during deactivation. This will basically prevent any operations on the fd and cannot be undone."
- 使用 logind 会话设备 API 的会话控制器（典型为 Wayland 合成器里的 libinput 后端）会收到 `PauseDevice`；文档明确："A device is never resumed if its session is inactive"，且 `PauseDevice` 先于 `Active` 变更发出，恢复时发 `ResumeDevice`。
- 因此：失活期间注入的事件无人读取/直接丢弃；恢复后旧描述符不可用，注入方必须重新打开设备节点并重试。

## 9. 依据来源

- loginctl(1)：<https://www.freedesktop.org/software/systemd/man/loginctl.html>
- org.freedesktop.login1(5)：<https://www.freedesktop.org/software/systemd/man/org.freedesktop.login1.html>
- Writing Desktop Environments（IdleHint/LockedHint 由桌面侧上报的约定）：<https://systemd.io/WRITING_DESKTOP_ENVIRONMENTS/>
- grim(1)：<https://man.archlinux.org/man/extra/grim/grim.1.en>
- xwd(1)：<https://manpages.ubuntu.com/manpages/jammy/en/man1/xwd.1.html>
- logind 设备管理补丁（evdev revoke）：<https://lists.freedesktop.org/archives/systemd-devel/2013-September/013258.html>
