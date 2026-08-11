---
name: ukui-system-control
description: openKylin UKUI 桌面统一系统控制：音量/静音/麦克风、屏幕亮度/显示模式/护眼/夜间/缩放、电源电量/电源模式/合盖/息屏、触摸板、任务栏、键盘、鼠标、OSD 屏幕提示、打开控制中心/系统应用、快捷键、WiFi/有线网络、蓝牙。通过 gdbus（org.ukui.Framework）与 nmcli 统一操作。
metadata:
  {
    "openclaw": { "os": ["linux"], "requires": { "bins": ["gdbus", "nmcli", "python3"] } },
  }
---

# UKUI 系统控制（ukui-system-control）

将 UKUI 桌面 12 类控制整合为单一脚本 `scripts/sysctl`，一个入口覆盖音量、屏幕、电源、触摸板、任务栏、键盘、鼠标、OSD、导航、快捷键、网络、蓝牙。所有命令源自 KylinBot 技能（`/usr/share/kylinbot/.kylinbot/workspace/skills/*/SKILL.md`）中已记载的 D-Bus/nmcli 方法，不发明新方法。

## 统一入口

```bash
scripts/sysctl <域> <子命令> [参数...]   # 执行
scripts/sysctl --dry-run <域> <子命令> ...   # 只打印将执行的命令，不实际执行
scripts/sysctl help                       # 列出全部子命令
```

> **写操作先 dry-run**：`set`/`mute`/`on`/`off`/`mode` 等子命令会改变系统状态。不确定影响时，先加 `--dry-run` 预览将执行的命令，确认无误再去掉执行。

## 12 域总览

| 域 | 功能 | 子命令 |
|----|------|--------|
| `volume` | 音量/静音/麦克风/设备切换 | `get` / `set <0-100>` / `mute` / `unmute` / `mute-status` / `device` / `device-set <设备> [端口]` / `mic-get` / `mic-set <0-100>` / `mic-mute` / `mic-unmute` |
| `screen` | 亮度/显示模式/护眼/夜间/缩放 | `brightness` / `brightness-get` / `brightness <0-100>` / `brightness-set <名> <0-100>` / `brightness-all <0-100>` / `mode [primary\|mirror\|extension\|secondary]` / `eyecare on\|off` / `eyecare-status` / `night on\|off` / `scale <1.0-2.0>` / `scale-status` / `autobright on\|off` / `increase` / `decrease` |
| `power` | 电量/电源模式/合盖/息屏 | `status` / `battery` / `state` / `time-empty` / `time-full` / `mode [0\|1\|2]` / `power-button [动作]` / `lid [动作]` / `screen-timeout-ac [秒]` / `screen-timeout-dc` / `sleep-timeout-ac` / `low-battery` / `low-battery-threshold` / `low-battery-notify` / `show-left-time` / `battery-present` / `lid-present` / `ac-policy` / `dc-policy` |
| `touchpad` | 开关/轻触/自然滚动/插鼠禁用 | `status` / `on` / `off` / `count` / `disable-on-mouse on\|off` / `disable-typing on\|off` / `tap on\|off` / `natural on\|off` / `scroll <0\|1\|2>` / `speed <数字>` |
| `panel` | 合并/位置/自动隐藏/锁定/托盘 | `mergestatus` / `merge <0\|1\|2>` / `location-status` / `location <0\|1\|2\|3>` / `sizepolicy-status` / `sizepolicy <0\|1\|2>` / `autohide-status` / `autohide on\|off` / `lock-status` / `lock on\|off` / `allscreens-status` / `allscreens on\|off` / `tray-all on\|off` / `taskicons <0\|1>` / `taskview on\|off` / `search on\|off` |
| `kbd` | 按键重复/CapsLock 提示 | `repeat-status` / `repeat on\|off` / `locktip-status` / `locktip on\|off` / `count` |
| `mouse` | 光标主题/速度/左手/滚轮 | `cursor-theme [主题]` / `cursor-size <尺寸>` / `speed <数字>` / `accel on\|off` / `wheel <值>` / `left-handed on\|off` / `natural-scroll on\|off` / `locate <0\|1\|2>` / `double-click <毫秒>` / `middle on\|off` / `count` |
| `osd` | 屏幕提示（仅显示） | `volume <值> <max>` / `volume-mute <值> <max> <bool>` / `brightness <值> <max>` / `flight on\|off` / `flight-osd <bool>` / `touchpad on\|off` / `touchpad-osd <bool>` / `mic on\|off` / `mic-osd <bool>` / `camera on\|off` / `camera-osd <bool>` / `audio on\|off` / `audio-osd <bool>` / `power-mode <perf\|eco\|auto>` / `power-mode-osd <0\|1\|2>` / `wifi on\|off` / `wifi-osd <bool>` / `custom <图标名>` / `bar <id> <值> <max>` |
| `nav` | 打开控制中心/系统应用 | `open <模块>`：audio display theme power bluetooth touchpad date shortcut keyboard wlan net userinfo screensaver screenlock notice upgrade security vino printer proxy hotspot area backup autostart login devicemanager monitor clock music video（亦接受方法全名如 `OpenUkccAudio`） |
| `shortcut` | 44 个快捷键方法 | 音量 `volume-up`/`volume-down`/`mute`/`mic-mute`、亮度 `bright-up`/`bright-down`、触摸板 `touchpad-toggle`/`on`/`off`、电源 `power-down`/`power-off`、网络 `wlan-toggle`/`flight-toggle`/`flight-on`/`flight-off`/`bluetooth-toggle`、截图 `screenshot`/`screenshot-window`/`screenshot-area`、打开应用 `file-manager`/`calculator`/`email`/`www`/`settings`/`terminal`/`search`/`sidebar`/`window-switch`/`screensaver`/`clipboard`/`kylin-manager`/`screencap`/`display-switch`/`performance-switch`/`ai-assistant`/`camera-toggle`、媒体键 `media-play`/`pause`/`playpause`/`stop`/`next`/`prev`/`repeat`/`shuffle`（亦接受方法名如 `VolumeUp`） |
| `net` | nmcli 网络管理 | `status` / `devices` / `connections` / `active` / `scan` / `wifi [on\|off]` / `connect <连接>` / `connect-wifi <SSID> [密码]` / `static-ip <连接> <IP/前缀> [网关] [DNS]` / `dhcp <连接>` / `disconnect <连接>` / `ethernet [on\|off]` |
| `bt` | 蓝牙管理 | `power on\|off` / `tray on\|off` / `discoverable on\|off` / `active-connection on\|off` / `audio-combine on\|off` / `scan on\|off` / `list` / `connect <地址>` / `info <地址>` |

## 使用示例

```bash
# 音量
scripts/sysctl volume get              # 查输出音量 → (67,)
scripts/sysctl volume set 60           # 音量调到 60
scripts/sysctl volume mute             # 静音
scripts/sysctl volume mic-set 50       # 麦克风音量 50

# 屏幕
scripts/sysctl screen brightness       # 查全部显示器亮度
scripts/sysctl screen brightness-get   # 主屏亮度 → (uint32 70,)
scripts/sysctl screen brightness 80    # 主屏亮度调到 80
scripts/sysctl screen eyecare on       # 开启护眼

# 电源
scripts/sysctl power status            # → 电量 100%，状态 充满，模式 平衡
scripts/sysctl power battery           # → (100,)
scripts/sysctl power mode 0            # 切到性能模式

# 触摸板 / 键盘 / 鼠标 / 任务栏
scripts/sysctl touchpad status         # → (true,)
scripts/sysctl kbd count               # → (2,)
scripts/sysctl mouse cursor-theme      # → ('dark-sense',)
scripts/sysctl panel mergestatus       # → (0,)  0=始终合并 1=从不 2=窗口满时

# OSD（仅显示，低风险可实测）
scripts/sysctl osd volume 60 100       # 显示音量条
scripts/sysctl osd power-mode perf     # 显示性能模式图标

# 打开应用
scripts/sysctl nav open audio          # 打开控制中心-声音
scripts/sysctl nav open monitor        # 打开系统监视器
scripts/sysctl shortcut terminal       # 打开终端
scripts/sysctl shortcut screenshot     # 全屏截图

# 网络
scripts/sysctl net status              # 设备状态
scripts/sysctl net scan                # 扫描 Wi-Fi
scripts/sysctl net wifi on             # 开 Wi-Fi
scripts/sysctl net connect-wifi MyWifi 密码123
scripts/sysctl net static-ip "有线连接 1" 192.168.1.100/24 192.168.1.1 8.8.8.8

# 蓝牙
scripts/sysctl bt power on
scripts/sysctl bt list
scripts/sysctl bt connect AA:BB:CC:DD:EE:FF

# 写操作预览（不执行）
scripts/sysctl --dry-run volume set 50
```

## 前置条件

- **系统**：openKylin 3.0（huanghe），UKUI 桌面会话，x86_64。
- **DBus session bus 可达**：`DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/1000/bus`；桌面会话内自动就绪。
- **服务**：`org.ukui.Framework` 运行中（UKUI 桌面登录后即有）。
- **命令**：`gdbus`、`nmcli`、`python3` 于 PATH。
- **蓝牙**：依赖上游 `ukui-bluetooth-cli.py`（`/usr/share/kylinbot/.kylinbot/workspace/skills/bluetooth/ukui-bluetooth-cli.py`），经 system bus `com.ukui.bluetooth` 工作，openKylin 预装 dbus-python。

## 技术栈

- 除蓝牙外全部走 session bus `org.ukui.Framework`：
  - `org.ukui.Framework.Devices.{Audio,Screen,Power,Touchpad,Keyboard,Mouse}`
  - `org.ukui.Framework.UI.{Panel,OsdServer}`
  - `org.ukui.Framework.Navigations`
  - `org.ukui.Framework.ShortcutNavigations`
- 网络走 `nmcli`（NetworkManager）。
- 蓝牙走上游 `ukui-bluetooth-cli.py`。

## 注意事项

1. **蓝牙无 disconnect**：上游 `ukui-bluetooth-cli.py` 无断开设备子命令（仅 `devConnect`/`getDevAttr`），勿发明不存在的命令；断开可用 `bt power off` 关适配器。
2. **亮度枚举空值**：`screen brightness`（GetAllScreenBrightness）返回 `@a(suuu) []` 属正常（服务端未枚举显示器），改查 `screen brightness-get` 得主屏值。
3. **CapsLock 提示机型限制**：`kbd locktip-status` 在部分机型报 `The machine does not support`，服务端不支持所致，非脚本故障。
4. **多屏缩放**：`screen scale-status`（GetScreenScale）在屏幕数量超限时报 `screen count beyond 1`，服务端行为。
5. **OSD 域仅显示**：`osd` 全部子命令只弹屏幕提示，不改变系统状态，可安全实测。
6. **参数校验**：脚本内置校验（音量 0-100、模式 0-2、位置 0-3 等），越界报错并返回非零退出码；读操作直接输出原始返回值。
