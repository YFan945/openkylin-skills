---
name: ukui-effect
description: 控制 openKylin UKUI 窗口特效：窗口透明度、窗口背景模糊的查询与设置。
metadata:
  {
    "openclaw": { "os": ["linux"], "requires": { "bins": ["gdbus"] } },
  }
---

# UKUI 窗口特效

通过 D-Bus `org.ukui.Framework.UI.Effects` 控制窗口特效。

基础命令：
```
gdbus call --session --dest org.ukui.Framework \
  --object-path /org/ukui/Framework/UI/Effects
```

## 窗口透明度

### 查询当前窗口透明度
```
METHOD org.ukui.Framework.UI.Effect.GetWindowOpacity
```

### 设置窗口透明度
```
METHOD org.ukui.Framework.UI.Effect.SetWindowOpacity uint32:{opacity}
```
范围 0（完全透明）到 100（完全不透明）。
例：`... --method org.ukui.Framework.UI.Effect.SetWindowOpacity 80`

## 窗口背景模糊

### 查询当前模糊状态
```
METHOD org.ukui.Framework.UI.Effect.GetWindowBlur
```

### 开启/关闭窗口背景模糊
```
METHOD org.ukui.Framework.UI.Effect.SetWindowBlur boolean:{enabled}
```

## 使用示例

- "透明度调到 70"
- "开启窗口背景模糊"
- "关闭背景模糊"
