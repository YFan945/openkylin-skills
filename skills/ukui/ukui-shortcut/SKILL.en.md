---
name: ukui-shortcut
description: Trigger openKylin UKUI shortcut actions: volume (up/down/mute/mic mute), brightness (up/down), touchpad toggle, WiFi/airplane mode/Bluetooth toggles, screenshots (full screen/window/area), app launching (file manager/terminal/calculator/email/browser, etc.), media controls (play/pause/next/previous), power actions, AI assistant, and camera toggle.
metadata:
  {
    "openclaw": { "os": ["linux"], "requires": { "bins": ["gdbus"] } },
  }
---

# UKUI Shortcut Actions

Trigger system shortcut actions via D-Bus `org.ukui.Framework.ShortcutNavigations`.

Base command:
```
gdbus call --session --dest org.ukui.Framework \
  --object-path /org/ukui/Framework/ShortcutNavigations
```

## Volume Control

| Method | Function |
|------|------|
| `VolumeUp` | Increase volume |
| `VolumeDown` | Decrease volume |
| `MuteToggleState` | Toggle mute |
| `MicMuteToggleState` | Toggle microphone mute |

## Brightness Control

| Method | Function |
|------|------|
| `BrightUp` | Increase brightness |
| `BrightDown` | Decrease brightness |

## Touchpad

| Method | Function |
|------|------|
| `TouchpadToggleState` | Toggle touchpad on/off |
| `TouchpadOn` | Enable the touchpad |
| `TouchpadOff` | Disable the touchpad |

## Network

| Method | Function |
|------|------|
| `ToggleWlanSwitch` | Toggle the WiFi switch |
| `ToggleFlightModeState` | Toggle airplane mode |
| `TurnOnFlightModeState` | Enable airplane mode |
| `TurnOffFlightModeState` | Disable airplane mode |
| `ToggleBluetoothState` | Toggle the Bluetooth switch |

## Screenshots

| Method | Function |
|------|------|
| `Screenshot` | Full-screen screenshot |
| `WindowScreenshot` | Window screenshot |
| `AreaScreenshot` | Area screenshot |

## Open Apps

| Method | Function |
|------|------|
| `OpenFileManager` | File manager |
| `OpenCalculator` | Calculator |
| `OpenEmail` | Email |
| `OpenWWW` | Browser |
| `OpenSettings` | Settings |
| `OpenTerminal` | Terminal |
| `OpenGlobalSearch` | Global search |
| `OpenUkuiSidebar` | Sidebar |
| `OpenWindowSwitch` | Window switcher |
| `OpenScreensaver` | Screensaver |
| `OpenClipboard` | Clipboard |
| `OpenKylinManager` | Kylin Manager |
| `OpenKylinScreencap` | Screen recording |
| `OpenDisplaySwitch` | Display switch |
| `SwitchPerformanceMode` | Switch power mode |
| `OpenAIassistant` | AI assistant |

## Media Controls

| Method | Function |
|------|------|
| `MediaPlay` | Play |
| `MediaPause` | Pause |
| `MediaPlaypause` | Play/pause toggle |
| `MediaStop` | Stop |
| `MediaNext` | Next track |
| `MediaPrevious` | Previous track |
| `MediaRepeat` | Repeat |
| `MediaShuffleKey` | Shuffle |

## Others

| Method | Function |
|------|------|
| `PowerDown` | Power button press |
| `PowerOff` | Power off |
| `CamToggleState` | Toggle the camera |

## Usage Examples

- "Take a screenshot" (full-screen screenshot)
- "Turn on airplane mode"
- "Open the terminal"
- "Next track"
- "Switch performance mode"
- "Mute" / "Mute the microphone"
- "Open the calculator"
