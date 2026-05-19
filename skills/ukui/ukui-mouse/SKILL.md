---
name: ukui-mouse
description: 控制 openKylin UKUI 鼠标设置：光标主题/大小、左右手、速度/加速、滚轮速度、双击速度、指针定位、自然滚动、中键开关。
metadata:
  {
    "openclaw": { "os": ["linux"], "requires": { "bins": ["gdbus"] } },
  }
---

# UKUI 鼠标设置

通过 D-Bus `org.ukui.Framework.Devices.Mouse` 配置鼠标。

基础命令：
```
gdbus call --session --dest org.ukui.Framework \
  --object-path /org/ukui/Framework/Devices/Mouse
```

## 光标

### 查询/设置光标主题
```
METHOD GetCursorTheme
METHOD SetCursorTheme string:{themeName}
```
例：`... --method org.ukui.Framework.Devices.Mouse.SetCursorTheme "default"`

### 设置光标大小
```
METHOD SetCursorSize uint32:{size}
```
例：`... --method org.ukui.Framework.Devices.Mouse.SetCursorSize 32`

## 左右手模式

### 开启/关闭左手模式
```
METHOD SetLeftHanded boolean:{enabled}
```
`true` = 左手（左右键互换）

## 速度与加速

### 设置鼠标速度
```
METHOD SetMotionAcceleration double:{speed}
```
例：`... --method org.ukui.Framework.Devices.Mouse.SetMotionAcceleration 0.6`

### 开启/关闭鼠标加速
```
METHOD SetMouseAccel boolean:{enabled}
```

## 滚轮

### 设置滚轮速度
```
METHOD SetWheelSpeed uint32:{speed}
```
例：`... --method org.ukui.Framework.Devices.Mouse.SetWheelSpeed 3`

### 开启/关闭自然滚动
```
METHOD SetNaturalScroll boolean:{enabled}
```

## 点击

### 设置双击速度（毫秒）
```
METHOD SetDoubleClick uint32:{ms}
```
例：`... --method org.ukui.Framework.Devices.Mouse.SetDoubleClick 400`

### 开启/关闭鼠标中键
```
METHOD SetMiddleButtonEnabled boolean:{enabled}
```

## 指针定位

### 设置指针定位方式
```
METHOD SetLocatePointer uint32:{mode}
```
- 0 = 不定位
- 1 = Ctrl 键定位
- 2 = 晃动定位

## 其他

### 查询鼠标数量
```
METHOD GetMouseCount
```

## 使用示例

- "光标调大到 32"
- "鼠标速度调 0.5"
- "开启 Ctrl 定位指针"
- "切到左手模式"
- "滚轮速度调到 4"
- "光标主题换成 default"
