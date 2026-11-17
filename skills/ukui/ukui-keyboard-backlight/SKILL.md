---
name: ukui-keyboard-backlight
description: 控制 openKylin UKUI 键盘设置：按键重复、CapsLock 提示、查询键盘数量。
metadata:
  {
    "openclaw": { "os": ["linux"], "requires": { "bins": ["gdbus"] } },
  }
---

# UKUI 键盘设置

通过 D-Bus `org.ukui.Framework.Devices.Keyboard` 配置键盘。

基础命令：
```
gdbus call --session --dest org.ukui.Framework \
  --object-path /org/ukui/Framework/Devices/Keyboard
```

## 按键重复

### 查询按键重复状态
```
METHOD org.ukui.Framework.Devices.Keyboard.GetRepeatState
```

### 开启/关闭按键重复
```
METHOD org.ukui.Framework.Devices.Keyboard.SetRepeatState boolean:{enabled}
```
- `true` = 开启重复输入
- `false` = 关闭

## CapsLock 提示

### 查询 CapsLock 提示状态
```
METHOD org.ukui.Framework.Devices.Keyboard.GetLockTipState
```

### 开启/关闭 CapsLock 提示
```
METHOD org.ukui.Framework.Devices.Keyboard.SetLockTipState boolean:{enabled}
```

## 其他

### 查询键盘数量
```
METHOD org.ukui.Framework.Devices.Keyboard.GetKbdCount
```

## 使用示例

- "开启按键重复"
- "开启 CapsLock 提示"
