---
name: ukui-volume
description: 控制 openKylin UKUI 音频：输出音量、静音、麦克风音量、输出/输入设备切换。通过 D-Bus 操作 PulseAudio/PipeWire。
metadata:
  {
    "openclaw": { "os": ["linux"], "requires": { "bins": ["gdbus"] } },
  }
---

# UKUI 音频控制

通过 D-Bus `org.ukui.Framework.Devices.Audio` 控制音频。

基础命令：
```
gdbus call --session --dest org.ukui.Framework \
  --object-path /org/ukui/Framework/Devices/Audio
```

## 输出音量

### 查询当前输出音量
```
METHOD org.ukui.Framework.Devices.Audio.getSinkVolume
```

### 设置输出音量（0-100）
```
METHOD org.ukui.Framework.Devices.Audio.setSinkVolume uint32:{volume}
```
例：`... --method org.ukui.Framework.Devices.Audio.setSinkVolume 60`

### 静音/取消静音
```
METHOD org.ukui.Framework.Devices.Audio.setSinkMute boolean:{muted}
```
- `true` = 静音
- `false` = 取消静音

### 查询静音状态
```
METHOD org.ukui.Framework.Devices.Audio.getSinkMute
```

## 输出设备

### 查询当前输出设备
```
METHOD org.ukui.Framework.Devices.Audio.getSinkDevice
```

### 切换输出设备
```
METHOD org.ukui.Framework.Devices.Audio.setSinkDevice string:{deviceName} string:{port}
```
例：`... --method org.ukui.Framework.Devices.Audio.setSinkDevice "alsa_output.pci-0000_00_1f.3.analog-stereo" "analog-output-speaker"`

## 麦克风

### 查询麦克风音量
```
METHOD org.ukui.Framework.Devices.Audio.getSourceVolume
```

### 设置麦克风音量（0-100）
```
METHOD org.ukui.Framework.Devices.Audio.setSourceVolume uint32:{volume}
```

### 麦克风静音/取消静音
```
METHOD org.ukui.Framework.Devices.Audio.setSourceMute boolean:{muted}
```

## 使用示例

- "音量调到 40"
- "静音" / "取消静音"
- "麦克风静音"
- "麦克风调到 50"
- "切换到扬声器输出"
