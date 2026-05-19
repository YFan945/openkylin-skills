---
name: ukui-shortcut
description: 触发 openKylin UKUI 快捷键功能：音量（增/减/静音/麦克风静音）、亮度（增/减）、触摸板开关、WiFi/飞行模式/蓝牙切换、截图（全屏/窗口/区域）、打开应用（文件管理器/终端/计算器/邮箱/浏览器等）、多媒体控制（播放/暂停/下一首/上一首）、电源开关、AI助手、摄像头开关。
metadata:
  {
    "openclaw": { "os": ["linux"], "requires": { "bins": ["gdbus"] } },
  }
---

# UKUI 快捷键操作

通过 D-Bus `org.ukui.Framework.ShortcutNavigations` 触发系统快捷键操作。

基础命令：
```
gdbus call --session --dest org.ukui.Framework \
  --object-path /org/ukui/Framework/ShortcutNavigations
```

## 音量控制

| 方法 | 功能 |
|------|------|
| `VolumeUp` | 增大音量 |
| `VolumeDown` | 减小音量 |
| `MuteToggleState` | 切换静音 |
| `MicMuteToggleState` | 切换麦克风静音 |

## 亮度控制

| 方法 | 功能 |
|------|------|
| `BrightUp` | 增加亮度 |
| `BrightDown` | 减少亮度 |

## 触摸板

| 方法 | 功能 |
|------|------|
| `TouchpadToggleState` | 切换触摸板开关 |
| `TouchpadOn` | 开启触摸板 |
| `TouchpadOff` | 关闭触摸板 |

## 网络

| 方法 | 功能 |
|------|------|
| `ToggleWlanSwitch` | 切换 WiFi 开关 |
| `ToggleFlightModeState` | 切换飞行模式 |
| `TurnOnFlightModeState` | 开启飞行模式 |
| `TurnOffFlightModeState` | 关闭飞行模式 |
| `ToggleBluetoothState` | 切换蓝牙开关 |

## 截图

| 方法 | 功能 |
|------|------|
| `Screenshot` | 全屏截图 |
| `WindowScreenshot` | 窗口截图 |
| `AreaScreenshot` | 区域截图 |

## 打开应用

| 方法 | 功能 |
|------|------|
| `OpenFileManager` | 文件管理器 |
| `OpenCalculator` | 计算器 |
| `OpenEmail` | 邮箱 |
| `OpenWWW` | 浏览器 |
| `OpenSettings` | 设置 |
| `OpenTerminal` | 终端 |
| `OpenGlobalSearch` | 全局搜索 |
| `OpenUkuiSidebar` | 侧边栏 |
| `OpenWindowSwitch` | 窗口切换 |
| `OpenScreensaver` | 屏保 |
| `OpenClipboard` | 剪贴板 |
| `OpenKylinManager` | 麒麟管家 |
| `OpenKylinScreencap` | 录屏 |
| `OpenDisplaySwitch` | 显示切换 |
| `SwitchPerformanceMode` | 切换电源模式 |
| `OpenAIassistant` | AI 助手 |

## 多媒体控制

| 方法 | 功能 |
|------|------|
| `MediaPlay` | 播放 |
| `MediaPause` | 暂停 |
| `MediaPlaypause` | 播放/暂停切换 |
| `MediaStop` | 停止 |
| `MediaNext` | 下一首 |
| `MediaPrevious` | 上一首 |
| `MediaRepeat` | 循环 |
| `MediaShuffleKey` | 随机播放 |

## 其他

| 方法 | 功能 |
|------|------|
| `PowerDown` | 电源键按下 |
| `PowerOff` | 关机 |
| `CamToggleState` | 切换摄像头 |

## 使用示例

- "帮我截图"（全屏截图）
- "开飞行模式"
- "打开终端"
- "下一首"
- "切换性能模式"
- "静音" / "麦克风静音"
- "打开计算器"
