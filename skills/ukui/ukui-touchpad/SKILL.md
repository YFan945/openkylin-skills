---
name: ukui-touchpad
description: 控制 openKylin UKUI 触摸板：开关、轻触点击、自然滚动、双指/边界滚动、打字禁用、插鼠标禁用、移动速度。
metadata:
  {
    "openclaw": { "os": ["linux"], "requires": { "bins": ["gdbus"] } },
  }
---

# UKUI 触摸板设置

通过 D-Bus `org.ukui.Framework.Devices.Touchpad` 配置触摸板。

基础命令：
```
gdbus call --session --dest org.ukui.Framework \
  --object-path /org/ukui/Framework/Devices/Touchpad
```

## 开关

### 查询触摸板开启状态
```
METHOD org.ukui.Framework.Devices.Touchpad.GetTouchpadEnabled
```

### 开启/关闭触摸板
```
METHOD org.ukui.Framework.Devices.Touchpad.SetTouchpadEnabled boolean:{enabled}
```

## 输入设置

### 轻触点击
```
METHOD org.ukui.Framework.Devices.Touchpad.SetTapToClick boolean:{enabled}
```

### 自然滚动
```
METHOD org.ukui.Framework.Devices.Touchpad.SetNaturalScroll boolean:{enabled}
```

### 滚动类型
```
METHOD org.ukui.Framework.Devices.Touchpad.SetScrollType uint32:{type}
```
- 0 = 无滚动
- 1 = 边界滚动（传统单边）
- 2 = 双指滚动

### 移动速度
```
METHOD org.ukui.Framework.Devices.Touchpad.SetMotionAcceleration double:{speed}
```
例：`... --method org.ukui.Framework.Devices.Touchpad.SetMotionAcceleration 0.8`

## 自动禁用

### 插入鼠标时禁用
```
METHOD org.ukui.Framework.Devices.Touchpad.SetDisableOnExternalMouse boolean:{enabled}
```

### 打字时禁用
```
METHOD org.ukui.Framework.Devices.Touchpad.SetDisableWhileTyping boolean:{enabled}
```

## 其他

### 查询触摸板数量
```
METHOD org.ukui.Framework.Devices.Touchpad.GetTouchpadCount
```

## 使用示例

- "打开触摸板"
- "开启轻触点击"
- "开启双指滚动"
- "插鼠标时自动关触摸板"
- "打字时禁用触摸板"
- "触摸板速度调到 0.8"
