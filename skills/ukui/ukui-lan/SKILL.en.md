---
name: ukui-lan
description: Control openKylin UKUI wired network: query the connection state, enable/disable wired networking.
metadata:
  {
    "openclaw": { "os": ["linux"], "requires": { "bins": ["gdbus"] } },
  }
---

# UKUI Wired Network Control

Control the wired network through D-Bus `org.ukui.Framework.Devices.LAN`.

Base command:
```
gdbus call --session --dest org.ukui.Framework \
  --object-path /org/ukui/Framework/Devices/LAN
```

## Query and Toggle

### Query the wired network state
```
METHOD org.ukui.Framework.Devices.LAN.IsEnable
```

### Enable/disable the wired network
```
METHOD org.ukui.Framework.Devices.LAN.Enable boolean:{enabled}
```
- `true` = enable
- `false` = disconnect

## Usage Examples

- "Is the wired network connected?"
- "Turn on the wired network"
- "Disconnect the wired network"
