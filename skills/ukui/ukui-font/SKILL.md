---
name: ukui-font
description: 设置 openKylin UKUI 字体：查询/设置字体族、字号（精确或按档位：小/中/大/超大）。
metadata:
  {
    "openclaw": { "os": ["linux"], "requires": { "bins": ["gdbus"] } },
  }
---

# UKUI 字体设置

通过 D-Bus `org.ukui.Framework.UI.Font` 设置字体。

基础命令：
```
gdbus call --session --dest org.ukui.Framework \
  --object-path /org/ukui/Framework/UI/Font
```

## 字体族

### 查询当前字体
```
METHOD org.ukui.Framework.UI.Font.GetFontFamily
```

### 设置字体
```
METHOD org.ukui.Framework.UI.Font.SetFontFamily string:{fontName}
```
例：`... --method org.ukui.Framework.UI.Font.SetFontFamily "Noto Sans CJK SC"`

## 字号

### 查询当前字号
```
METHOD org.ukui.Framework.UI.Font.GetFontSize
```

### 设置字号（精确值）
```
METHOD org.ukui.Framework.UI.Font.SetFontSize double:{size}
```
例：`... --method org.ukui.Framework.UI.Font.SetFontSize 12`

### 设置字号（按档位）
```
METHOD org.ukui.Framework.UI.Font.SetFontSizeWithType string:{type}
```
档位对应值：
- `"s"` = 10px（小）
- `"m"` = 12px（中）
- `"l"` = 13.5px（大）
- `"xl"` = 15px（超大）

### 查询当前字号档位
```
METHOD org.ukui.Framework.UI.Font.GetFontSizeWithType
```

## 使用示例

- "现在用的什么字体"
- "字体改成 Noto Sans CJK SC"
- "字号调到 12"
- "字号改成大号"
- "字号改成中号"
