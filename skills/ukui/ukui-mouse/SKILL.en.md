---
name: ukui-mouse
description: Control openKylin UKUI mouse settings: cursor theme/size, left/right hand mode, speed/acceleration, wheel speed, double-click speed, pointer location, natural scrolling, middle button toggle.
metadata:
  {
    "openclaw": { "os": ["linux"], "requires": { "bins": ["gdbus"] } },
  }
---

# UKUI Mouse Settings

Configure the mouse through D-Bus `org.ukui.Framework.Devices.Mouse`.

Base command:
```
gdbus call --session --dest org.ukui.Framework \
  --object-path /org/ukui/Framework/Devices/Mouse
```

## Cursor

### Query/set the cursor theme
```
METHOD GetCursorTheme
METHOD SetCursorTheme string:{themeName}
```
Example: `... --method org.ukui.Framework.Devices.Mouse.SetCursorTheme "default"`

### Set the cursor size
```
METHOD SetCursorSize uint32:{size}
```
Example: `... --method org.ukui.Framework.Devices.Mouse.SetCursorSize 32`

## Left/Right Hand Mode

### Enable/disable left-hand mode
```
METHOD SetLeftHanded boolean:{enabled}
```
`true` = left-handed (swap the left and right buttons)

## Speed and Acceleration

### Set the mouse speed
```
METHOD SetMotionAcceleration double:{speed}
```
Example: `... --method org.ukui.Framework.Devices.Mouse.SetMotionAcceleration 0.6`

### Enable/disable mouse acceleration
```
METHOD SetMouseAccel boolean:{enabled}
```

## Wheel

### Set the wheel speed
```
METHOD SetWheelSpeed uint32:{speed}
```
Example: `... --method org.ukui.Framework.Devices.Mouse.SetWheelSpeed 3`

### Enable/disable natural scrolling
```
METHOD SetNaturalScroll boolean:{enabled}
```

## Clicking

### Set the double-click speed (milliseconds)
```
METHOD SetDoubleClick uint32:{ms}
```
Example: `... --method org.ukui.Framework.Devices.Mouse.SetDoubleClick 400`

### Enable/disable the middle button
```
METHOD SetMiddleButtonEnabled boolean:{enabled}
```

## Pointer Location

### Set the pointer location method
```
METHOD SetLocatePointer uint32:{mode}
```
- 0 = no location
- 1 = locate with the Ctrl key
- 2 = locate by shaking

## Others

### Query the number of mice
```
METHOD GetMouseCount
```

## Usage Examples

- "Increase the cursor size to 32"
- "Set the mouse speed to 0.5"
- "Enable locating the pointer with Ctrl"
- "Switch to left-hand mode"
- "Set the wheel speed to 4"
- "Change the cursor theme to default"
