# 有线网络 (LAN) 对话测试

## 测试流程

### 1. 查状态
> 有线网络通着吗

```
gdbus call --session --dest org.ukui.Framework \
  --object-path /org/ukui/Framework/Devices/LAN \
  --method org.ukui.Framework.Devices.LAN.IsEnable
```

### 2. 开启有线
> 打开有线网络

```
gdbus call --session --dest org.ukui.Framework \
  --object-path /org/ukui/Framework/Devices/LAN \
  --method org.ukui.Framework.Devices.LAN.Enable true
```

### 3. 关闭有线
> 断开有线网络

```
gdbus call --session --dest org.ukui.Framework \
  --object-path /org/ukui/Framework/Devices/LAN \
  --method org.ukui.Framework.Devices.LAN.Enable false
```

---

## 完整对话样例

**你**: 有线网络状态
**誩**: ✅ 已连接

**你**: 断开有线
**誩**: ✅ 有线网络已断开
