---
name: ukui-theme
description: 控制 openKylin UKUI 主题：深色/浅色/自适应切换、全局主题设置、强调色、图标/光标/声音主题、窗口圆角、Qt/GTK 风格。
metadata:
  {
    "openclaw": { "os": ["linux"], "requires": { "bins": ["gdbus"] } },
  }
---

# UKUI 主题设置

通过 D-Bus `org.ukui.Framework.UI.Theme` 设置主题。

基础命令：
```
gdbus call --session --dest org.ukui.Framework \
  --object-path /org/ukui/Framework/UI/Theme
```

## 查询

### 查询当前主题信息
```
METHOD GetGlobalThemeName      — 全局主题名
METHOD GetThemeMode            — 主题模式（0=浅色 1=深色 2=自适应）
METHOD GetThemeColor           — 强调色
METHOD GetIconThemeName        — 图标主题
```

### 查询可用列表
```
METHOD GetStyleThemeList       — 可用的主题列表
METHOD GetIconThemeList        — 可用的图标主题列表
METHOD GetCursorThemeList      — 可用的光标主题列表
METHOD GetSoundThemeList       — 可用的声音主题列表
```

### 查询 Qt/GTK 风格
```
METHOD GetQtStyleName
METHOD GetGtkStyleName
```

### 是否用户自定义过
```
METHOD IsUserCustomized
```

## 主题模式

### 设置主题模式
```
METHOD SetThemeMode uint32:{mode}
```
- `0` = 浅色
- `1` = 深色
- `2` = 自适应

## 全局主题

### 设置全局主题
```
METHOD SetGlobalThemeName string:{name}
```
例：`... --method org.ukui.Framework.UI.Theme.SetGlobalThemeName "Light-Seeking"`

## 强调色

### 设置强调色（Hex）
```
METHOD SetThemeColor string:{hexColor}
```
例：`... --method org.ukui.Framework.UI.Theme.SetThemeColor "#2A88FE"`

## 图标主题

### 设置图标主题
```
METHOD SetIconThemeName string:{name}
```
例：`... --method org.ukui.Framework.UI.Theme.SetIconThemeName "ukui-icon-theme-default"`

## 窗口圆角

### 设置窗口圆角
```
METHOD SetWindowRadius string:{radius}
```
例：`... --method org.ukui.Framework.UI.Theme.SetWindowRadius "8px"`

## 使用示例

- "切到深色模式" / "切回浅色模式"
- "自适应模式"
- "强调色改成蓝色 #2A88FE"
- "有哪些主题可用"
- "换成寻光主题"
- "窗口圆角改成 8px"
- "图标主题换成 ukui-icon-theme-fashion"
