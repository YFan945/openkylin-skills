# 蓝牙 (Bluetooth) 对话测试

## 测试流程

### 1. 查状态
> 蓝牙开着吗

```
gdbus call --session --dest org.ukui.Framework \
  --object-path /org/ukui/Framework/Devices/Bluetooth \
  --method org.ukui.Framework.Devices.Bluetooth.IsEnable
```

### 2. 开启蓝牙
> 打开蓝牙

```
gdbus call --session --dest org.ukui.Framework \
  --object-path /org/ukui/Framework/Devices/Bluetooth \
  --method org.ukui.Framework.Devices.Bluetooth.Enable true
```

### 3. 关闭蓝牙
> 关掉蓝牙

```
gdbus call --session --dest org.ukui.Framework \
  --object-path /org/ukui/Framework/Devices/Bluetooth \
  --method org.ukui.Framework.Devices.Bluetooth.Enable false
```

### 4. 查设备列表
> 蓝牙设备有哪些

```
gdbus call --session --dest org.ukui.Framework \
  --object-path /org/ukui/Framework/Devices/Bluetooth \
  --method org.ukui.Framework.Devices.Bluetooth.GetAllDevices
```

### 5. 开关某个设备
> 连接/断开某个蓝牙设备

```
gdbus call --session --dest org.ukui.Framework \
  --object-path /org/ukui/Framework/Devices/Bluetooth \
  --method org.ukui.Framework.Devices.Bluetooth.SetDeviceState "XX:XX:XX:XX:XX:XX" true
```

---

## 完整对话样例

**你**: 帮我打开蓝牙
**誩**: ✅ 蓝牙已开启

**你**: 有哪些蓝牙设备
**誩**: 当前连接的设备：[xx:xx:xx:xx:xx:xx 蓝牙音箱]

**你**: 关掉蓝牙
**誩**: ✅ 蓝牙已关闭
