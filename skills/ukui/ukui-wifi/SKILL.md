# 无线网络 (WIFI) 对话测试

## 测试流程

### 1. 查状态
> WiFi开着吗

```
gdbus call --session --dest org.ukui.Framework \
  --object-path /org/ukui/Framework/Devices/WIFI \
  --method org.ukui.Framework.Devices.WIFI.IsEnable
```

### 2. 开启WiFi
> 打开WiFi

```
gdbus call --session --dest org.ukui.Framework \
  --object-path /org/ukui/Framework/Devices/WIFI \
  --method org.ukui.Framework.Devices.WIFI.Enable true
```

### 3. 关闭WiFi
> 关掉WiFi

```
gdbus call --session --dest org.ukui.Framework \
  --object-path /org/ukui/Framework/Devices/WIFI \
  --method org.ukui.Framework.Devices.WIFI.Enable false
```

### 4. 查设备列表
> WiFi设备有哪些

```
gdbus call --session --dest org.ukui.Framework \
  --object-path /org/ukui/Framework/Devices/WIFI \
  --method org.ukui.Framework.Devices.WIFI.GetAllDevices
```

---

## 完整对话样例

**你**: WiFi状态
**誩**: ✅ 当前已开启

**你**: 关掉WiFi
**誩**: ✅ WiFi已关闭

**你**: 再打开
**誩**: ✅ WiFi已开启
