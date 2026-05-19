---
name: ukui-wallpaper
description: 设置 openKylin UKUI 桌面壁纸：查询/更换壁纸图片、设置壁纸显示方式（缩放/居中/平铺/拉伸）。
metadata:
  {
    "openclaw": { "os": ["linux"], "requires": { "bins": ["gdbus"] } },
  }
---

# UKUI 壁纸设置

通过 D-Bus `org.ukui.Framework.UI.Background` 设置桌面壁纸。

基础命令：
```
gdbus call --session --dest org.ukui.Framework \
  --object-path /org/ukui/Framework/UI/Wallpaper
```

## 壁纸文件

### 查询当前壁纸路径
```
METHOD org.ukui.Framework.UI.Background.GetBackgroundFile
```

### 设置壁纸
```
METHOD org.ukui.Framework.UI.Background.SetBackgroundFile string:{filePath}
```
例：`... --method org.ukui.Framework.UI.Background.SetBackgroundFile "/usr/share/backgrounds/ukui/default.jpg"`

常用壁纸目录：`/usr/share/backgrounds/`

## 显示方式

### 查询当前壁纸显示方式
```
METHOD org.ukui.Framework.UI.Background.GetBackgroundOption
```

### 查询支持的显示方式
```
METHOD org.ukui.Framework.UI.Background.GetSupportedBackgroundOptions
```

### 设置壁纸显示方式
```
METHOD org.ukui.Framework.UI.Background.SetBackgroundOption string:{option}
```
常见选项：
- `"zoomed"` — 缩放
- `"centered"` — 居中
- `"scaled"` — 缩放适应
- `"stretched"` — 拉伸
- `"tiled"` — 平铺

## 使用示例

- "当前壁纸是什么"
- "把壁纸换成 /usr/share/backgrounds/xxx.jpg"
- "壁纸显示方式改成居中"
- "改成缩放显示"
