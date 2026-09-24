---
name: ukui-keyboard-backlight
description: Control openKylin UKUI keyboard settings: key repeat, CapsLock notification, and querying the number of keyboards.
metadata:
  {
    "openclaw": { "os": ["linux"], "requires": { "bins": ["gdbus"] } },
  }
---

# UKUI Keyboard Settings

Configure the keyboard through D-Bus `org.ukui.Framework.Devices.Keyboard`.

Base command:
```
gdbus call --session --dest org.ukui.Framework \
  --object-path /org/ukui/Framework/Devices/Keyboard
```

## Key Repeat

### Query the key repeat state
```
METHOD org.ukui.Framework.Devices.Keyboard.GetRepeatState
```

### Enable/disable key repeat
```
METHOD org.ukui.Framework.Devices.Keyboard.SetRepeatState boolean:{enabled}
```
- `true` = enable key repeat
- `false` = disable

## CapsLock Notification

### Query the CapsLock notification state
```
METHOD org.ukui.Framework.Devices.Keyboard.GetLockTipState
```

### Enable/disable the CapsLock notification
```
METHOD org.ukui.Framework.Devices.Keyboard.SetLockTipState boolean:{enabled}
```

## Others

### Query the number of keyboards
```
METHOD org.ukui.Framework.Devices.Keyboard.GetKbdCount
```

## Usage Examples

- "Enable key repeat"
- "Enable the CapsLock notification"
