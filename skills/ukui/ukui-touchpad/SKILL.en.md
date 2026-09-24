---
name: ukui-touchpad
description: Control openKylin UKUI touchpad settings: enable/disable, tap-to-click, natural scrolling, two-finger/edge scrolling, disable while typing, disable when a mouse is connected, and pointer speed.
metadata:
  {
    "openclaw": { "os": ["linux"], "requires": { "bins": ["gdbus"] } },
  }
---

# UKUI Touchpad Settings

Configure the touchpad via D-Bus `org.ukui.Framework.Devices.Touchpad`.

Base command:
```
gdbus call --session --dest org.ukui.Framework \
  --object-path /org/ukui/Framework/Devices/Touchpad
```

## Enable/Disable

### Query whether the touchpad is enabled
```
METHOD org.ukui.Framework.Devices.Touchpad.GetTouchpadEnabled
```

### Enable/disable the touchpad
```
METHOD org.ukui.Framework.Devices.Touchpad.SetTouchpadEnabled boolean:{enabled}
```

## Input Settings

### Tap-to-click
```
METHOD org.ukui.Framework.Devices.Touchpad.SetTapToClick boolean:{enabled}
```

### Natural scrolling
```
METHOD org.ukui.Framework.Devices.Touchpad.SetNaturalScroll boolean:{enabled}
```

### Scrolling type
```
METHOD org.ukui.Framework.Devices.Touchpad.SetScrollType uint32:{type}
```
- 0 = no scrolling
- 1 = edge scrolling (traditional single-edge)
- 2 = two-finger scrolling

### Pointer speed
```
METHOD org.ukui.Framework.Devices.Touchpad.SetMotionAcceleration double:{speed}
```
Example: `... --method org.ukui.Framework.Devices.Touchpad.SetMotionAcceleration 0.8`

## Automatic Disable

### Disable when an external mouse is plugged in
```
METHOD org.ukui.Framework.Devices.Touchpad.SetDisableOnExternalMouse boolean:{enabled}
```

### Disable while typing
```
METHOD org.ukui.Framework.Devices.Touchpad.SetDisableWhileTyping boolean:{enabled}
```

## Miscellaneous

### Query the number of touchpads
```
METHOD org.ukui.Framework.Devices.Touchpad.GetTouchpadCount
```

## Usage Examples

- "Turn on the touchpad"
- "Enable tap-to-click"
- "Enable two-finger scrolling"
- "Turn off the touchpad automatically when a mouse is plugged in"
- "Disable the touchpad while typing"
- "Set the touchpad speed to 0.8"
