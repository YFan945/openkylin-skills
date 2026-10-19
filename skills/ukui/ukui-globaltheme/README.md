# UKUI Global Theme Skill

## 概述

本技能主要用于新增系统UKUI主题的配置。通过此技能，您可以创建和管理UKUI桌面环境的全局主题。

## 目录结构

主题配置文件位于 `references/globaltheme/` 目录下，目前包含以下主题：
- HeYin（和印）主题
- Light-Seeking（寻光）主题

默认使用的是寻光（Light-Seeking）主题。新增的主题也需要放在这个目录下。

## 主题文件说明

每个主题文件夹包含以下文件：

### 预览图片
- `preview.png` 和 `v11-preview.png`：尺寸为1640*1080的桌面效果图，两者可以相同，当主题壁纸更新时，这两个图片也要更新，保持跟壁纸一致
- `xcedu-preview.png`：尺寸为1920*1080的教育版系统主题示意图
- 还可以生成一张 1920*1080 的壁纸（.jpg）到该目录，一套主题不管是深色还是浅色只需要一个壁纸不需要分深浅，且需要跟 `preview.png`, `v11-preview.png` 内容相同，后续拷贝到 `/usr/share/backgrounds/` 里面，文件名与 `wallPaperPath` 字段对应上则切换主题时默认壁纸切换到这个图片

### DesignToken配置文件
- 浅色主题：`k[widgetThemeName]-light.css`
- 深色主题：`k[widgetThemeName]-dark.css`

其中：
- 文件名必须以"k"开头
- 浅色主题以"-light.css"结尾，深色主题以"-dark.css"结尾
- 中间部分对应`theme.conf`文件中`[qt]`段下的`widgetThemeName`字段值

### 配置文件
- `theme.yaml`：主题元数据和配置模式，所有主题的结构相同
- `theme.conf`：主题实际配置值，包含以下段落：

#### [generic] 段
包含主题的本地化名称，如：
- `Name[zh_CN]`：中文显示的主题名称
- `Name[**]`：对应各种语言显示的主题名称

#### [color-schemes] 段
- `defaultLightDarkMode`：默认使用的主题模式（light/dark）
- `supportLightDarkMode`：是否支持深浅主题切换

#### [effect] 段
包含特效相关配置字段

#### [gtk] 段
GTK应用配置：
- `accent`：GTK高亮色
- `darkThemeName`：深色主题名称
- `lightThemeName`：浅色主题名称
- `themeName`：默认主题名称

#### [qt] 段
Qt应用配置：
- `accentRole`：高亮色
- `darkThemeName`：深色主题名称
- `lightThemeName`：浅色主题名称
- `widgetThemeName`：默认主题名称

#### [wallpaper] 段
- `wallPaperPath`：桌面背景图片路径

#### [xdg] 段
- `cursorThemeName`：光标主题
- `iconThemeName`：图标主题

## DesignToken CSS文件规范

DesignToken配置文件需要遵循以下规范：

### 字段要求
- CSS文件中的DT字段数量不得少于Light-Seeking主题中的`kdefault-light.css`文件
- 字段的key格式必须与`kdefault-light.css`或`kfashion-light.css`保持一致，包括大小写和顺序
- value格式必须保持一致，可采用以下形式：
  - `var(**)` 引用其他变量
  - `rgba(0, 0, 0, 1)` 表示颜色
  - `linear-gradient(180deg, rgba(255, 255, 255, 0.1) 0%, rgba(0, 0, 0, 0.1) 100%), rgba(114, 46, 209, 1)` 表示渐变
    - 180deg表示上下渐变（目前仅支持0deg或180deg）
    - 最后一个rgba值为基色
    - 第一个rgba值与基色叠加形成渐变起始色
    - 第二个rgba值与基色叠加形成渐变结束色
  - 数值格式如`6px`需保持格式一致，仅允许值变化
  - 复合格式如`0px 4px 20px 0px rgba(0, 0, 0, 0.2)`需保持格式一致，仅允许值变化
  - 字体规格如`400 12px "noto sans cjk sc"`需保持格式一致，仅允许值变化

### 特别注意
- 所有key必须与`kdefault-light.css`保持一致，包括大小写
- 所有value格式必须与`kdefault-light.css`或`kfashion-light.css`一致
- 每个key对应的value格式必须与`kdefault-light.css`或`kfashion-light.css`这两个CSS文件保持一致
- 描边相关变量如果表示颜色，value应仅为颜色值

## 全局配置文件 (globaltheme.conf)

`globaltheme` 目录下的 `globaltheme.conf` 是一个全局配置文件，对所有主题都生效。主要包含系统配置的高亮色及对应语言的翻译。

### [theme-color] 高亮色配置

目前已有 `kbrand1` - `kbrand9` 九个高亮色。

**新增高亮色规则**：
- 可以新增 `kbrand10`、`kbrand11` 等，依次往后添加
- **只能增不能减**，不能删除已有的高亮色
- 新增高亮色的值格式要与 `kbrand1-9` 保持一致（RGBA 格式）

### window-radius 圆角配置

目前只支持以下三个字段：
- `bigRadius` - 大圆角，如 `"12,8"` 表示窗口圆角 12，控件圆角 8
- `mediumRadius` - 中圆角
- `noRadius` - 无圆角

值是可以调整的。

### transparency 透明度配置

`transparency="0.35,1"` 表示透明度可以从 0.35 到 1，值也是可以变化的。

### 语言翻译

后面是各种语言下这些内容对应的翻译。
