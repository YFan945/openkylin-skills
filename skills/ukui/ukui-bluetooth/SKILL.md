---
name: ukui-bluetooth
description: 控制 openKylin UKUI 蓝牙：开关蓝牙、查询蓝牙状态、列出设备、连接/断开指定设备。
metadata:
  {
    "openclaw": { "os": ["linux"], "requires": { "bins": ["gdbus"] } },
  }
---

# UKUI 蓝牙控制

通过 D-Bus `org.ukui.Framework.Devices.Bluetooth` 控制蓝牙。

基础命令：
```
gdbus call --session --dest org.ukui.Framework \
  --object-path /org/ukui/Framework/Devices/Bluetooth
```

## 查询与开关

### 查询蓝牙开关状态
```
METHOD org.ukui.Framework.Devices.Bluetooth.IsEnable
```

### 开启/关闭蓝牙
```
METHOD org.ukui.Framework.Devices.Bluetooth.Enable boolean:{enabled}
```
- `true` = 开启
- `false` = 关闭

## 设备管理

### 列出所有蓝牙设备
```
METHOD org.ukui.Framework.Devices.Bluetooth.GetAllDevices
```
返回已配对/已连接设备列表。

### 连接/断开指定设备
```
METHOD org.ukui.Framework.Devices.Bluetooth.SetDeviceState string:{macAddress} boolean:{connected}
```
例：`... --method org.ukui.Framework.Devices.Bluetooth.SetDeviceState "XX:XX:XX:XX:XX:XX" true`

## 使用示例

- "蓝牙开着吗"
- "打开蓝牙"
- "关掉蓝牙"
- "蓝牙设备有哪些"
- "连接蓝牙音箱"
