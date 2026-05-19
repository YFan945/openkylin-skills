---
name: ukui-navigation
description: 打开 openKylin UKUI 系统应用和设置页面：控制中心各分类、系统监视器、设备管理器、闹钟、音乐/视频播放器。
metadata:
  {
    "openclaw": { "os": ["linux"], "requires": { "bins": ["gdbus"] } },
  }
---

# UKUI 系统导航

通过 D-Bus `org.ukui.Framework.Navigations` 打开系统应用和设置页面。

基础命令：
```
gdbus call --session --dest org.ukui.Framework \
  --object-path /org/ukui/Framework/Navigations
```

## 控制中心页面

| 功能 | 方法 | 用户说 |
|------|------|--------|
| 声音设置 | `OpenUkccAudio` | 打开声音设置 |
| 显示器设置 | `OpenUkccDisplay` | 打开显示设置 |
| 主题设置 | `OpenUkccTheme` | 打开主题设置 |
| 电源管理 | `OpenUkccPower` | 打开电源设置 |
| 蓝牙 | `OpenUkccBluetooth` | 打开蓝牙设置 |
| 触摸板 | `OpenUkccTouchpad` | 打开触摸板设置 |
| 日期时间 | `OpenUkccDate` | 打开日期时间 |
| 快捷键 | `OpenUkccShortcut` | 打开快捷键设置 |
| 键盘/输入法 | `OpenUkccKeyboard` | 打开键盘设置 |
| 无线网络 | `OpenUkccWlanconnect` | 打开网络设置 |
| 有线网络 | `OpenUkccNetconnect` | 打开有线网络设置 |
| 用户信息 | `OpenUkccUserInfo` | 打开用户信息 |
| 屏保 | `OpenUkccScreensaver` | 打开屏保设置 |
| 锁屏 | `OpenUkccScreenlock` | 打开锁屏设置 |
| 通知 | `OpenUkccNotice` | 打开通知设置 |
| 系统更新 | `OpenUkccUpgrade` | 打开系统更新 |
| 安全中心 | `OpenUkccSecurityCenter` | 打开安全中心 |
| 远程桌面 | `OpenUkccVino` | 打开远程桌面 |
| 打印机 | `OpenUkccPrinter` | 打开打印机设置 |
| 网络代理 | `OpenUkccProxy` | 打开代理设置 |
| 移动热点 | `OpenUkccMobileHotspot` | 打开移动热点 |
| 区域语言 | `OpenUkccArea` | 打开区域语言 |
| 备份还原 | `OpenUkccBackup` | 打开备份还原 |
| 开机自启 | `OpenUkccAutostart` | 打开开机自启 |
| 登录选项 | `OpenUkccLoginOptions` | 打开登录设置 |

调用方式：
```
METHOD org.ukui.Framework.Navigations.OpenUkcc{PageName}
```
例：`... --method org.ukui.Framework.Navigations.OpenUkccAudio`

## 系统应用

| 功能 | 方法 | 用户说 |
|------|------|--------|
| 设备管理器 | `OpenKyomDeviceManager` | 打开设备管理器 |
| 系统监视器 | `OpenUksmAbout` | 打开系统监视器 |
| 闹钟 | `OpenUkClock` | 打开闹钟 |
| 音乐播放器 | `OpenKyMusic` | 打开音乐播放器 |
| 视频播放器 | `OpenKyVideo` | 打开视频播放器 |

## 使用示例

- "打开系统监视器"
- "打开显示器设置"
- "打开闹钟"
- "打开蓝牙设置"
- "打开声音设置"
