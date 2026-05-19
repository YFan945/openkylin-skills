---
name: ukui-osd
description: 在 openKylin UKUI 桌面显示 OSD（屏幕显示）通知：音量条、亮度条、飞行模式、触摸板/麦克风/摄像头/WiFi 状态、电源模式、自定义图标/进度条。
metadata:
  {
    "openclaw": { "os": ["linux"], "requires": { "bins": ["gdbus"] } },
  }
---

# UKUI OSD 通知显示

通过 D-Bus `org.ukui.Framework.UI.OsdServer` 显示 OSD 通知。

基础命令：
```
gdbus call --session --dest org.ukui.Framework \
  --object-path /org/ukui/Framework/UI/OsdServer
```

## 音量 OSD

### 音量条
```
METHOD ShowVolumeBar uint32:{current} uint32:{max}
```

### 音量条 + 静音状态
```
METHOD ShowVolumeBarWithMute uint32:{current} uint32:{max} boolean:{muted}
```

## 亮度 OSD

### 亮度条
```
METHOD ShowBrightnessBar uint32:{current} uint32:{max}
```

## 飞行模式

```
METHOD ShowFlightModeOSD boolean:{enabled}
METHOD ShowFlightModeOn
METHOD ShowFlightModeOff
```

## 触摸板状态

```
METHOD ShowTouchpadStatusOSD boolean:{enabled}
METHOD ShowTouchpadStatusOn
METHOD ShowTouchpadStatusOff
```

## 麦克风状态

```
METHOD ShowMicrophoneStatusOSD boolean:{enabled}
METHOD ShowMicrophoneStatusOn
METHOD ShowMicrophoneStatusOff
```

## 摄像头状态

```
METHOD ShowCameraStatusOSD boolean:{enabled}
METHOD ShowCameraStatusOn
METHOD ShowCameraStatusOff
```

## 音频状态

```
METHOD ShowAudioStatusOSD boolean:{enabled}
METHOD ShowAudioStatusOn
METHOD ShowAudioStatusOff
```

## WiFi 状态

```
METHOD ShowWifiModeOSD boolean:{enabled}
METHOD ShowWifiModeOn
METHOD ShowWifiModeOff
```

## 电源模式

```
METHOD ShowPowerModeOSD uint32:{mode}
METHOD ShowPowerModePerformance
METHOD ShowPowerModeEco
METHOD ShowPowerModeAuto
```

## 自定义

### 自定义图标 OSD
```
METHOD ShowCustomOSD string:{iconName}
```

### 自定义进度条
```
METHOD ShowBarWindow string:{barName} uint32:{current} uint32:{max}
```

## 使用示例

- "显示音量 OSD 60/100"
- "显示亮度 OSD 70%"
- "显示飞行模式已开"
- "显示触摸板已关"
- "显示性能模式"
