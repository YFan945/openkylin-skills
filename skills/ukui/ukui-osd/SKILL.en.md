---
name: ukui-osd
description: Display OSD (on-screen display) notifications on the openKylin UKUI desktop: volume bar, brightness bar, flight mode, touchpad/microphone/camera/WiFi status, power mode, custom icon/progress bar.
metadata:
  {
    "openclaw": { "os": ["linux"], "requires": { "bins": ["gdbus"] } },
  }
---

# UKUI OSD Notification Display

Display OSD notifications through D-Bus `org.ukui.Framework.UI.OsdServer`.

Base command:
```
gdbus call --session --dest org.ukui.Framework \
  --object-path /org/ukui/Framework/UI/OsdServer
```

## Volume OSD

### Volume bar
```
METHOD ShowVolumeBar uint32:{current} uint32:{max}
```

### Volume bar + mute state
```
METHOD ShowVolumeBarWithMute uint32:{current} uint32:{max} boolean:{muted}
```

## Brightness OSD

### Brightness bar
```
METHOD ShowBrightnessBar uint32:{current} uint32:{max}
```

## Flight Mode

```
METHOD ShowFlightModeOSD boolean:{enabled}
METHOD ShowFlightModeOn
METHOD ShowFlightModeOff
```

## Touchpad Status

```
METHOD ShowTouchpadStatusOSD boolean:{enabled}
METHOD ShowTouchpadStatusOn
METHOD ShowTouchpadStatusOff
```

## Microphone Status

```
METHOD ShowMicrophoneStatusOSD boolean:{enabled}
METHOD ShowMicrophoneStatusOn
METHOD ShowMicrophoneStatusOff
```

## Camera Status

```
METHOD ShowCameraStatusOSD boolean:{enabled}
METHOD ShowCameraStatusOn
METHOD ShowCameraStatusOff
```

## Audio Status

```
METHOD ShowAudioStatusOSD boolean:{enabled}
METHOD ShowAudioStatusOn
METHOD ShowAudioStatusOff
```

## WiFi Status

```
METHOD ShowWifiModeOSD boolean:{enabled}
METHOD ShowWifiModeOn
METHOD ShowWifiModeOff
```

## Power Mode

```
METHOD ShowPowerModeOSD uint32:{mode}
METHOD ShowPowerModePerformance
METHOD ShowPowerModeEco
METHOD ShowPowerModeAuto
```

## Custom

### Custom icon OSD
```
METHOD ShowCustomOSD string:{iconName}
```

### Custom progress bar
```
METHOD ShowBarWindow string:{barName} uint32:{current} uint32:{max}
```

## Usage Examples

- "Show the volume OSD 60/100"
- "Show the brightness OSD at 70%"
- "Show flight mode enabled"
- "Show the touchpad disabled"
- "Show performance mode"
