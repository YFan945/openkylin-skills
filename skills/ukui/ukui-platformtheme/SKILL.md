---
name: ukui-platformtheme
version: 1.0.0
description: 本技能配置 UKUI 桌面环境的主题、图标、字体、壁纸等设置（切换主题配置、字体、壁纸等等），通过相关设置的 gsettings 命令进行切换。
author: KylinSoft Co., Ltd.
license: LGPL-3.0
tags:
  - ukui
  - gsettings
  - dconf
  - desktop-theme
minOpenClawVersion: "2.1.0"
---

# UKUI GSettings 配置参考

> 📚 配置 UKUI 桌面环境的主题、图标、字体、壁纸等设置（切换主题配置、字体、壁纸等等）

## 关联 Skill

本 skill 与 **ukui-globaltheme** skill 有紧密关联：

| Skill | 功能定位 | 主要用途 |
|-------|---------|---------|
| **ukui-globaltheme** | 新建主题 | 创建新主题的配置文件、DesignToken CSS/QML、预览图等 |
| **ukui-platformtheme** | 配置主题 | 通过 gsettings 命令切换、修改已有主题的样式、图标、字体等 |

**何时需要同时使用**：
- 创建新主题后，需要使用本 skill 的 gsettings 命令应用/测试新主题
- 修改主题配置时，可能需要同时参考两个 skill 的内容
- 完整的主题开发流程通常涉及两个 skill 的配合使用

**文档导航**: [`README.md`](README.md) · [`主题速查.md`](references/主题速查.md) · [`设置详解.md`](references/设置详解.md) · [`常用命令.md`](references/常用命令.md)

---

## 核心 Schema

### org.ukui.style

系统主题配置核心 schema。切换完整主题时需同时设置以下 keys：

| Key | 说明 | 类型 | 范围/可选值 |
|-----|------|------|-------------|
| `style-name` | 窗口外观深浅 | 枚举 | `ukui-light`, `ukui-dark`, `ukui-default` |
| `icon-theme-name` | 图标主题 | 枚举 | `ukui-icon-theme-default/fashion/classical` |
| `widget-theme-name` | 控件主题 | 枚举 | `default`, `fashion`, `classical` |
| `theme-color` | 强调色 | 字符串 | RGBA 格式：`R, G, B, A` |
| `system-font` | 系统字体 | 字符串 | 字体名称 |
| `system-font-size` | 字体大小 | 整数 | 10-15 |
| `window-radius` | 窗口圆角 | 字符串 | `"外圆角，内圆角"` |
| `menu-transparency` | 毛玻璃透明度 | 整数 | 35-100 |

### org.ukui.peripherals-mouse

外设配置 schema：

| Key | 说明 | 类型 | 可选值 |
|-----|------|------|--------|
| `cursor-theme` | 光标主题 | 字符串 | `dark-sense`, `DMZ-White`, `blue-crystal` |

### org.mate.background

桌面背景配置 schema：

| Key | 说明 | 类型 | 格式 |
|-----|------|------|------|
| `picture-filename` | 壁纸路径 | 字符串 | 文件路径 |
| `primary-color` | 背景色 | 字符串 | HEX 格式：`#RRGGBB` |

---

## 预设主题配置

完整命令见 [`references/主题速查.md`](references/主题速查.md#一键切换命令)

### 寻光主题（浅色）

```bash
gsettings set org.ukui.style style-name "ukui-light" && \
gsettings set org.ukui.style icon-theme-name "ukui-icon-theme-default" && \
gsettings set org.ukui.style widget-theme-name "default" && \
gsettings set org.ukui.style theme-color "55, 144, 250, 1" && \
gsettings set org.ukui.peripherals-mouse cursor-theme "dark-sense"
```

### 和印主题（深色）

```bash
gsettings set org.ukui.style style-name "ukui-dark" && \
gsettings set org.ukui.style icon-theme-name "ukui-icon-theme-fashion" && \
gsettings set org.ukui.style widget-theme-name "fashion" && \
gsettings set org.ukui.style theme-color "120,115,245,1" && \
gsettings set org.ukui.peripherals-mouse cursor-theme "DMZ-White"
```

### 启典主题（经典）

```bash
gsettings set org.ukui.style style-name "ukui-light" && \
gsettings set org.ukui.style icon-theme-name "ukui-icon-theme-classical" && \
gsettings set org.ukui.style widget-theme-name "classical" && \
gsettings set org.ukui.style theme-color "55, 144, 250, 1" && \
gsettings set org.ukui.peripherals-mouse cursor-theme "blue-crystal"
```

---

## 常用值映射

| 设置项 | 寻光 | 和印 | 启典 |
|--------|------|------|------|
| style-name | ukui-light | ukui-dark | ukui-light |
| icon-theme-name | ukui-icon-theme-default | ukui-icon-theme-fashion | ukui-icon-theme-classical |
| widget-theme-name | default | fashion | classical |
| theme-color | 55, 144, 250, 1 | 120,115,245,1 | 55, 144, 250, 1 |
| cursor-theme | dark-sense | DMZ-White | blue-crystal |

详细对照表见 [`references/主题速查.md`](references/主题速查.md)

---

## 快速参考

### 查询当前设置

```bash
echo "=== 当前主题 ===" && \
echo "风格：$(gsettings get org.ukui.style style-name)" && \
echo "图标：$(gsettings get org.ukui.style icon-theme-name)" && \
echo "颜色：$(gsettings get org.ukui.style theme-color)" && \
echo "光标：$(gsettings get org.ukui.peripherals-mouse cursor-theme)"
```

### 常用命令

| 操作 | 命令 |
|------|------|
| 查询设置 | `gsettings get org.ukui.style <key>` |
| 修改设置 | `gsettings set org.ukui.style <key> <value>` |
| 重置设置 | `gsettings reset org.ukui.style <key>` |
| 查看可选值 | `gsettings range org.ukui.style <key>` |
| 查看说明 | `gsettings describe org.ukui.style <key>` |

更多命令见 [`references/常用命令.md`](references/常用命令.md)

---

## 注意事项

| 项目 | 说明 |
|------|------|
| **权限** | 普通用户即可，无需 sudo |
| **生效** | 部分设置需注销重新登录 |
| **备份** | 修改前建议备份当前设置 |
| **兼容性** | 仅适用于 UKUI 桌面环境 |

### 切换新增主题

本 skill 中提到的寻光、和印、启典都是系统默认主题。如果要切换到**新增的主题**：

- **全局主题**：查看 `/usr/share/config/globaltheme/` 目录下的文件夹，文件夹名即为主题名
- **确认主题是否存在**：进入该目录下的主题文件夹，查看 `theme.conf` 文件中的翻译（如 `Name[zh_CN]`）是否有想要切换的主题名字
  - 如果有对应名字 → 该主题存在，可以切换
  - 如果没有对应名字 → 该主题不存在
- 主题文件夹内容结构及字段含义参考 **ukui-globaltheme** skill

### 切换新增光标主题

本 skill 中提到的 `dark-sense`、`DMZ-White`、`blue-crystal` 是系统默认光标主题。如果要切换到**新增的光标主题**：

- 查看 `/usr/share/icons/` 目录下的光标主题文件夹
- 新光标主题的生成步骤参考 **ukui-globaltheme** skill

---

## 相关文档

| 文档 | 用途 |
|------|------|
| [`README.md`](README.md) | 快速入门指南 |
| [`references/主题速查.md`](references/主题速查.md) | 完整配置对照表 |
| [`references/设置详解.md`](references/设置详解.md) | 设置项详细说明 |
| [`references/常用命令.md`](references/常用命令.md) | 命令速查与故障排除 |

---

**文档版本**: 1.0  
**最后更新**: 2026-03-26  
**适用系统**: Ubuntu Kylin / UKUI 桌面环境
