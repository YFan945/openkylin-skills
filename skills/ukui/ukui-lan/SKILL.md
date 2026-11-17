---
name: ukui-lan
description: 控制 openKylin UKUI 有线网络：查询连接状态、开启/关闭有线网络。
metadata:
  {
    "openclaw": { "os": ["linux"], "requires": { "bins": ["gdbus"] } },
  }
---

# UKUI 有线网络控制

通过 D-Bus `org.ukui.Framework.Devices.LAN` 控制有线网络。

基础命令：
```
gdbus call --session --dest org.ukui.Framework \
  --object-path /org/ukui/Framework/Devices/LAN
```

## 查询与开关

### 查询有线网络状态
```
METHOD org.ukui.Framework.Devices.LAN.IsEnable
```

### 开启/关闭有线网络
```
METHOD org.ukui.Framework.Devices.LAN.Enable boolean:{enabled}
```
- `true` = 开启
- `false` = 断开

## 使用示例

- "有线网络通着吗"
- "打开有线网络"
- "断开有线网络"
