---
name: ukui-navigation
description: Open openKylin UKUI system applications and settings pages: control center categories, system monitor, device manager, alarm clock, music/video players.
metadata:
  {
    "openclaw": { "os": ["linux"], "requires": { "bins": ["gdbus"] } },
  }
---

# UKUI System Navigation

Open system applications and settings pages through D-Bus `org.ukui.Framework.Navigations`.

Base command:
```
gdbus call --session --dest org.ukui.Framework \
  --object-path /org/ukui/Framework/Navigations
```

## Control Center Pages

| Feature | Method | User says |
|------|------|--------|
| Sound settings | `OpenUkccAudio` | Open sound settings |
| Display settings | `OpenUkccDisplay` | Open display settings |
| Theme settings | `OpenUkccTheme` | Open theme settings |
| Power management | `OpenUkccPower` | Open power settings |
| Bluetooth | `OpenUkccBluetooth` | Open Bluetooth settings |
| Touchpad | `OpenUkccTouchpad` | Open touchpad settings |
| Date and time | `OpenUkccDate` | Open date and time |
| Shortcuts | `OpenUkccShortcut` | Open shortcut settings |
| Keyboard/input method | `OpenUkccKeyboard` | Open keyboard settings |
| Wireless network | `OpenUkccWlanconnect` | Open network settings |
| Wired network | `OpenUkccNetconnect` | Open wired network settings |
| User information | `OpenUkccUserInfo` | Open user information |
| Screen saver | `OpenUkccScreensaver` | Open screensaver settings |
| Screen lock | `OpenUkccScreenlock` | Open screen lock settings |
| Notifications | `OpenUkccNotice` | Open notification settings |
| System update | `OpenUkccUpgrade` | Open system update |
| Security center | `OpenUkccSecurityCenter` | Open the security center |
| Remote desktop | `OpenUkccVino` | Open remote desktop |
| Printers | `OpenUkccPrinter` | Open printer settings |
| Network proxy | `OpenUkccProxy` | Open proxy settings |
| Mobile hotspot | `OpenUkccMobileHotspot` | Open the mobile hotspot |
| Region and language | `OpenUkccArea` | Open region and language |
| Backup and restore | `OpenUkccBackup` | Open backup and restore |
| Startup applications | `OpenUkccAutostart` | Open startup applications |
| Login options | `OpenUkccLoginOptions` | Open login settings |

Invocation:
```
METHOD org.ukui.Framework.Navigations.OpenUkcc{PageName}
```
Example: `... --method org.ukui.Framework.Navigations.OpenUkccAudio`

## System Applications

| Feature | Method | User says |
|------|------|--------|
| Device manager | `OpenKyomDeviceManager` | Open the device manager |
| System monitor | `OpenUksmAbout` | Open the system monitor |
| Alarm clock | `OpenUkClock` | Open the alarm clock |
| Music player | `OpenKyMusic` | Open the music player |
| Video player | `OpenKyVideo` | Open the video player |

## Usage Examples

- "Open the system monitor"
- "Open the display settings"
- "Open the alarm clock"
- "Open the Bluetooth settings"
- "Open the sound settings"
