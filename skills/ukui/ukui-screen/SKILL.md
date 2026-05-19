---
name: ukui-screen
description: 控制 openKylin UKUI 屏幕设置：亮度调节（全局/单屏/主屏）、显示模式切换（镜像/扩展/仅主屏/仅第二屏）、护眼模式、夜间模式、缩放率、自动亮度。
metadata:
  {
    "openclaw": { "os": ["linux"], "requires": { "bins": ["gdbus"] } },
  }
---

# UKUI 屏幕控制

通过 D-Bus `org.ukui.Framework.Devices.Screen` 控制显示设置。

基础命令前缀：
```
gdbus call --session --dest org.ukui.Framework \
  --object-path /org/ukui/Framework/Devices/Screen
```

## 亮度查询与设置

### 查所有显示器亮度
```
METHOD GetPrimaryScreenBrightness
```
返回主屏亮度值。

### 查所有屏幕亮度
```
METHOD org.ukui.Framework.Devices.Screen.GetAllScreenBrightness
```

### 设置主屏亮度（0-100）
```
METHOD SetPrimaryScreenBrightness uint32:{brightness}
```
例：`... --method org.ukui.Framework.Devices.Screen.SetPrimaryScreenBrightness 60`

### 设置指定屏幕亮度
```
METHOD SetScreenBrightness string:{displayName} uint32:{brightness}
```
例：`... --method org.ukui.Framework.Devices.Screen.SetScreenBrightness "HDMI-A-1" 80`

### 统一所有屏幕亮度
```
METHOD SetAllScreenSameBrightness uint32:{brightness}
```
例：`... --method org.ukui.Framework.Devices.Screen.SetAllScreenSameBrightness 100`

## 显示模式

### 查询当前显示模式
```
METHOD GetScreenMode
```
返回值：`primaryScreenOnlyMode` / `mirrorScreenMode` / `extensionMode` / `secondaryScreenOnlyMode`

### 切换显示模式
```
METHOD SetScreenMode string:{mode}
```
可选值：
- `"primaryScreenOnlyMode"` — 仅主屏
- `"mirrorScreenMode"` — 镜像/复制
- `"extensionMode"` — 扩展
- `"secondaryScreenOnlyMode"` — 仅第二屏

## 护眼与夜间模式

### 查询护眼状态
```
METHOD IsEyeCareEnabled
```

### 开启/关闭护眼模式
```
METHOD SetEyeCareEnabled boolean:{enabled}
```

### 开启/关闭夜间模式
```
METHOD SetNightModeEnable boolean:{enabled}
```

## 缩放

### 查询缩放率
```
METHOD GetScreenScale
```

### 设置缩放率
```
METHOD SetScreenScale double:{scale}
```
例：`... --method org.ukui.Framework.Devices.Screen.SetScreenScale 1.25`（125%缩放）

## 自动亮度

### 开启/关闭自动亮度
```
METHOD SetAutoBrightBrightnessEnable boolean:{enabled}
```

## 快捷键（笔记本）

### 增亮
```
METHOD IncreaseBuiltinScreenBrightness
```

### 减亮
```
METHOD DecreaseBuiltinBrightness
```

## 使用示例

- "亮度调到 60" → 调用 `SetPrimaryScreenBrightness 60`
- "HDMI 调到 80" → 调用 `SetScreenBrightness "HDMI-A-1" 80`
- "切到扩展模式" → 调用 `SetScreenMode "extensionMode"`
- "开启护眼模式" → 调用 `SetEyeCareEnabled true`
- "缩放调到 125%"
- "两台显示器都调到 100"
