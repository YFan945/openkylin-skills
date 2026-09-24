---
name: ukui-bluetooth
description: Control openKylin UKUI Bluetooth: toggle Bluetooth, query Bluetooth status, list devices, connect/disconnect a specified device.
metadata:
  {
    "openclaw": { "os": ["linux"], "requires": { "bins": ["gdbus"] } },
  }
---

# UKUI Bluetooth Control

Control Bluetooth through D-Bus `org.ukui.Framework.Devices.Bluetooth`.

Base command:
```
gdbus call --session --dest org.ukui.Framework \
  --object-path /org/ukui/Framework/Devices/Bluetooth
```

## Query and Toggle

### Query the Bluetooth switch state
```
METHOD org.ukui.Framework.Devices.Bluetooth.IsEnable
```

### Enable/disable Bluetooth
```
METHOD org.ukui.Framework.Devices.Bluetooth.Enable boolean:{enabled}
```
- `true` = enable
- `false` = disable

## Device Management

### List all Bluetooth devices
```
METHOD org.ukui.Framework.Devices.Bluetooth.GetAllDevices
```
Returns the list of paired/connected devices.

### Connect/disconnect a specified device
```
METHOD org.ukui.Framework.Devices.Bluetooth.SetDeviceState string:{macAddress} boolean:{connected}
```
Example: `... --method org.ukui.Framework.Devices.Bluetooth.SetDeviceState "XX:XX:XX:XX:XX:XX" true`

## Usage Examples

- "Is Bluetooth on?"
- "Turn on Bluetooth"
- "Turn off Bluetooth"
- "What Bluetooth devices are there?"
- "Connect to the Bluetooth speaker"
