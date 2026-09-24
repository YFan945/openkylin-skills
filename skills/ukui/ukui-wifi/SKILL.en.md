---
name: ukui-wifi
description: Control openKylin UKUI wireless networking: toggle WiFi, query the status, and list WiFi devices.
metadata:
  {
    "openclaw": { "os": ["linux"], "requires": { "bins": ["gdbus"] } },
  }
---

# UKUI WiFi Control

Control wireless networking via D-Bus `org.ukui.Framework.Devices.WIFI`.

Base command:
```
gdbus call --session --dest org.ukui.Framework \
  --object-path /org/ukui/Framework/Devices/WIFI
```

## Queries and Toggle

### Query the WiFi switch status
```
METHOD org.ukui.Framework.Devices.WIFI.IsEnable
```

### Enable/disable WiFi
```
METHOD org.ukui.Framework.Devices.WIFI.Enable boolean:{enabled}
```
- `true` = on
- `false` = off

## Device List

### List WiFi devices
```
METHOD org.ukui.Framework.Devices.WIFI.GetAllDevices
```

## Usage Examples

- "Is WiFi on"
- "Turn on WiFi"
- "Turn off WiFi"
- "What WiFi devices are there"
