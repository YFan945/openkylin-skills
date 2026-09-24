---
name: ukui-screen
description: Control openKylin UKUI display settings: brightness adjustment (all screens/specific screen/primary), display mode switching (mirror/extend/primary only/secondary only), eye care mode, night mode, scale factor, and automatic brightness.
metadata:
  {
    "openclaw": { "os": ["linux"], "requires": { "bins": ["gdbus"] } },
  }
---

# UKUI Display Control

Control display settings via D-Bus `org.ukui.Framework.Devices.Screen`.

Base command prefix:
```
gdbus call --session --dest org.ukui.Framework \
  --object-path /org/ukui/Framework/Devices/Screen
```

## Brightness Query and Settings

### Query the primary screen brightness
```
METHOD GetPrimaryScreenBrightness
```
Returns the primary screen brightness value.

### Query the brightness of all screens
```
METHOD org.ukui.Framework.Devices.Screen.GetAllScreenBrightness
```

### Set the primary screen brightness (0-100)
```
METHOD SetPrimaryScreenBrightness uint32:{brightness}
```
Example: `... --method org.ukui.Framework.Devices.Screen.SetPrimaryScreenBrightness 60`

### Set the brightness of a specific screen
```
METHOD SetScreenBrightness string:{displayName} uint32:{brightness}
```
Example: `... --method org.ukui.Framework.Devices.Screen.SetScreenBrightness "HDMI-A-1" 80`

### Set all screens to the same brightness
```
METHOD SetAllScreenSameBrightness uint32:{brightness}
```
Example: `... --method org.ukui.Framework.Devices.Screen.SetAllScreenSameBrightness 100`

## Display Modes

### Query the current display mode
```
METHOD GetScreenMode
```
Return values: `primaryScreenOnlyMode` / `mirrorScreenMode` / `extensionMode` / `secondaryScreenOnlyMode`

### Switch the display mode
```
METHOD SetScreenMode string:{mode}
```
Valid values:
- `"primaryScreenOnlyMode"` — primary screen only
- `"mirrorScreenMode"` — mirror/duplicate
- `"extensionMode"` — extend
- `"secondaryScreenOnlyMode"` — secondary screen only

## Eye Care and Night Mode

### Query the eye care status
```
METHOD IsEyeCareEnabled
```

### Enable/disable eye care mode
```
METHOD SetEyeCareEnabled boolean:{enabled}
```

### Enable/disable night mode
```
METHOD SetNightModeEnable boolean:{enabled}
```

## Scaling

### Query the scale factor
```
METHOD GetScreenScale
```

### Set the scale factor
```
METHOD SetScreenScale double:{scale}
```
Example: `... --method org.ukui.Framework.Devices.Screen.SetScreenScale 1.25` (125% scaling)

## Automatic Brightness

### Enable/disable automatic brightness
```
METHOD SetAutoBrightBrightnessEnable boolean:{enabled}
```

## Brightness Hotkeys (Laptop)

### Increase brightness
```
METHOD IncreaseBuiltinScreenBrightness
```

### Decrease brightness
```
METHOD DecreaseBuiltinBrightness
```

## Usage Examples

- "Set the brightness to 60" → call `SetPrimaryScreenBrightness 60`
- "Set HDMI to 80" → call `SetScreenBrightness "HDMI-A-1" 80`
- "Switch to extend mode" → call `SetScreenMode "extensionMode"`
- "Enable eye care mode" → call `SetEyeCareEnabled true`
- "Set the scaling to 125%"
- "Set both monitors to 100"
