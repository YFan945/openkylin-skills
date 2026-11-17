---
name: ukui-wifi
description: 控制 openKylin UKUI 无线网络：开关 WiFi、查询状态、列出 WiFi 设备。
metadata:
  {
    "openclaw": { "os": ["linux"], "requires": { "bins": ["gdbus"] } },
  }
---

# UKUI WiFi 控制

通过 D-Bus `org.ukui.Framework.Devices.WIFI` 控制无线网络。

基础命令：
```
gdbus call --session --dest org.ukui.Framework \
  --object-path /org/ukui/Framework/Devices/WIFI
```

## 查询与开关

### 查询 WiFi 开关状态
```
METHOD org.ukui.Framework.Devices.WIFI.IsEnable
```

### 开启/关闭 WiFi
```
METHOD org.ukui.Framework.Devices.WIFI.Enable boolean:{enabled}
```
- `true` = 开启
- `false` = 关闭

## 设备列表

### 列出 WiFi 设备
```
METHOD org.ukui.Framework.Devices.WIFI.GetAllDevices
```

## 使用示例

- "WiFi 开着吗"
- "打开 WiFi"
- "关掉 WiFi"
- "WiFi 设备有哪些"
