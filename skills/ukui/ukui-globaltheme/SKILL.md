---
name: ukui-globaltheme
version: 1.0.0
description: 本技能提供创建和配置 UKUI 全局主题的综合指导，主要用于创建新主题，包括新颜色、图标、光标、壁纸和应用样式等。
author: KylinSoft Co., Ltd.
license: LGPL-3.0
tags:
  - ukui
  - globaltheme
  - theme
  - desktop-theme
minOpenClawVersion: "2.1.0"
---

# UKUI 全局主题配置指南

我是 ukui-globaltheme 的 skills，主要用来新增UKUI全局系统主题的配置，包括但不限于主题的DesignToken文件（即系统主题控件颜色相关的配置），该主题对应的默认壁纸的配置。

## 关联 Skill

本 skill 与 **ukui-platformtheme** skill 有紧密关联：

| Skill | 功能定位 | 主要用途 |
|-------|---------|---------|
| **ukui-globaltheme** | 新建主题 | 创建新主题的配置文件、DesignToken CSS/QML、预览图等 |
| **ukui-platformtheme** | 配置主题 | 通过 gsettings 命令切换、修改已有主题的样式、图标、字体等 |

**何时需要同时使用**：
- 创建新主题后，需要使用 ukui-platformtheme 的 gsettings 命令应用/测试新主题
- 修改主题配置时，可能需要同时参考两个 skill 的内容
- 完整的主题开发流程通常涉及两个 skill 的配合使用

## 概述

UKUI 全局主题系统允许自定义整个桌面环境的外观，包括颜色、图标、光标、壁纸和应用样式。

---

# 第一部分：创建新主题完整流程

> 本部分按顺序列出创建新主题所需的全部步骤，涉及的文件细节见后面「第二部分：主题目录结构与配置文件详解」。

## 1. 创建新主题前的用户询问

在开始创建之前，**必须**向用户确认以下 7 项关键信息：

### 1.1 主色调/色系选择

| 色系 | RGB 示例 | 适用场景 |
|-----|---------|---------|
| **蓝色系** | (55, 144, 250) | 商务、科技、稳重风格 |
| **绿色系** | (76, 175, 80) | 自然、清新、环保风格 |
| **紫色系** | (156, 39, 176) | 艺术、创意、神秘风格 |
| **红色系** | (244, 67, 54) | 活力、热情、警示风格 |
| **橙色系** | (255, 152, 0) | 温暖、活力、创意风格 |
| **青色系** | (0, 188, 212) | 现代、科技、清爽风格 |
| **粉色系** | (233, 30, 99) | 时尚、浪漫、柔和风格 |
| **灰色系** | (158, 158, 158) | 简约、专业、低调风格 |
| **棕色系** | (121, 85, 72) | 复古、自然、稳重风格 |
| **自定义** | 用户指定 RGB | 根据用户需求定制 |

### 1.2 主题风格选择

| 风格 | 特点 | 设计元素 |
|-----|------|---------|
| **现代简约** | 线条简洁、色彩纯净 | 小圆角、低饱和度、扁平化 |
| **经典复古** | 传统美学、怀旧感 | 大圆角、暖色调、渐变效果 |
| **科技未来** | 科技感、冷色调 | 中等圆角、蓝/青色系、透明效果 |
| **自然清新** | 亲近自然、舒适感 | 中等圆角、绿/棕色系、柔和配色 |
| **商务专业** | 正式、稳重、高效 | 小圆角、蓝/灰色系、高对比度 |
| **活泼可爱** | 活力、趣味、年轻 | 大圆角、亮色系、圆润设计 |
| **暗黑风格** | 深色背景、神秘感 | 深色背景、高亮强调色、发光效果 |
| **自定义风格** | 用户描述具体风格 | 根据用户需求定制 |

### 1.3 深浅模式设置

**⚠️ 默认要求：新主题必须同时支持深浅双模式。**

| 选项 | 说明 | 配置影响 |
|-----|------|---------|
| **支持切换（默认）** | 支持深浅主题切换 | supportLightDarkMode=true，需提供两套 CSS |
| **仅浅色** | 只提供浅色主题 | defaultLightDarkMode=light, supportLightDarkMode=false |
| **仅深色** | 只提供深色主题 | defaultLightDarkMode=dark, supportLightDarkMode=false |

### 1.4 特效设置选择

| 特效 | 说明 | 配置影响 |
|-----|------|---------|
| **窗口模糊** | 窗口背景模糊效果 | blurEnabled=true, supportBlur=true |
| **窗口透明** | 窗口透明度效果 | transparencyBlur=65, transparencyNoBlur=90 |
| **窗口圆角** | 窗口边缘圆角 | windowRadius="12,8" |
| **动画效果** | UI 动画过渡 | animationDuration=150, supportAnimation=true |
| **无特效** | 简洁无特效 | 所有特效设置为 false |

### 1.5 壁纸风格选择

| 壁纸风格 | 说明 | 适用主题 |
|---------|------|---------|
| **抽象几何** | 几何图形、抽象设计 | 现代简约、科技未来 |
| **自然风景** | 山水、植物、天空 | 自然清新、经典复古 |
| **城市建筑** | 建筑、城市景观 | 商务专业、现代简约 |
| **艺术插画** | 艺术作品、插画 | 活泼可爱、艺术风格 |
| **纯色渐变** | 纯色或渐变背景 | 现代简约、商务专业 |
| **用户提供** | 用户自定义壁纸 | 任意风格 |

### 1.6 光标主题关联

| 选项 | 说明 |
|-----|------|
| **需要创建** | 创建与全局主题配套的光标主题，**默认以新主题的高亮色系为基础**生成光标颜色 |
| **使用现有** | 使用系统已有的光标主题（如 dark-sense、blue-crystal） |
| **稍后决定** | 先创建全局主题，光标主题稍后再处理 |

**默认规则**：
- 如果用户选择创建新光标主题，**光标颜色默认使用新全局主题的高亮色（accent/accentRole）**
- 例如：新主题高亮色为绿色 `(76, 175, 80)`，则光标填充色和边框色自动基于绿色系生成

### 1.7 主题命名

| 命名方式 | 说明 | 示例 |
|---------|------|------|
| **中文名称** | 中文显示名称 | 嫩绿、晨曦、暮色 |
| **英文名称** | 英文标识名称 | green-light、aurora、vintage |
| **多语言名称** | 提供多种语言翻译 | Name[zh_CN], Name[en_US] 等 |

## 2. 创建前的强制检查清单

在开始创建主题之前，**必须**确认以下信息已从用户处获取：

- [ ] 主题名称（中文 + 英文标识）
- [ ] 主色调/色系（RGB 值）
- [ ] 深浅模式支持（默认支持深浅双模式）
- [ ] 特效设置（模糊、透明、圆角、动画）
- [ ] 壁纸路径或风格

## 3. 创建新主题的设计原则

**1. 默认支持深浅双模式**
- 新主题配置文件**默认应同时提供浅色和深色两套配置**（`supportLightDarkMode=true`）
- 除非用户明确要求仅浅色或仅深色，否则不要只生成单一模式
- 两套 CSS 文件（`k[theme]-light.css` 和 `k[theme]-dark.css`）都必须生成

**2. 颜色调整不应局限于 kbrand 字段**
- `--kbrand1` ~ `--kbrand9` 等 kbrand 相关字段**仅作为参考值**，不会被主题框架实际使用（高亮色由 `globaltheme.conf` 统一管理，状态色由框架自动计算）
- 新主题的视觉差异化应通过调整**非 kbrand 类 DT 字段**实现：
  - `--kgray-*` 灰度色系：根据主题风格调整基调（如冷蓝灰、暖黄灰、纯灰等）
  - `--kcontain-*` 背景色：容器、面板的背景色调
  - `--kfont-*` 字体色：文字颜色的明暗、冷暖
  - `--kshadow-*` 阴影：可加入与主题色呼应的微色调（如红色主题用暗红阴影）
  - `--kradius-*` 圆角：根据风格调整锐利或柔和程度
- **目标**：整套配色方案要协调统一，符合当前主题的整体风格，而不是只换个主色

**3. 背景图片应融入主题元素**
- 壁纸不应是随意选择的图片，而应**与主题的色系、风格、元素相呼应**
- 壁纸的色调、氛围应与 CSS 中的 `--kgray-*`、`--kcontain-*` 等背景色协调
- 预览图（`preview.png`、`v11-preview.png`）内容应与壁纸保持一致

## 4. 标准创建步骤（必须严格按顺序执行）

### 步骤 1：复制现有主题文件夹作为模板

```bash
cp -r references/globaltheme/Light-Seeking references/globaltheme/NewTheme
```

### 步骤 2：清理模板中不需要的旧主题文件

**⚠️ 复制模板后，必须立即删除旧主题的专属文件，避免新主题目录中残留无关文件。**

```bash
# 删除参考主题的 CSS 文件（文件名与旧主题 widgetThemeName 相关）
rm -f references/globaltheme/NewTheme/kdefault-light.css
rm -f references/globaltheme/NewTheme/kdefault-dark.css

# 删除参考主题的 QML 文件
rm -f references/globaltheme/NewTheme/kdefaultLight.qml
rm -f references/globaltheme/NewTheme/kdefaultDark.qml

# 删除参考主题的壁纸文件
rm -f references/globaltheme/NewTheme/*.jpg

# 删除参考主题的预览图（后续会生成新的）
rm -f references/globaltheme/NewTheme/preview.png
rm -f references/globaltheme/NewTheme/v11-preview.png
rm -f references/globaltheme/NewTheme/xcedu-preview.png
```

**验证清理结果**：清理后主题目录应只剩 `theme.conf` 和 `theme.yaml` 两个文件：
```bash
ls references/globaltheme/NewTheme/
# 应只输出：theme.conf  theme.yaml
```

### 步骤 3：修改 theme.conf

- 更新 `[generic]` 段的 `Name[zh_CN]`、`Name[en_US]` 等本地化名称
- 更新 `[qt]` 段的 `accentRole` 为新主题高亮色（RGBA 格式，如 `"255,152,0,1"`）
- 更新 `[qt]` 段的 `widgetThemeName` 为新主题的标识名（如 `orangeglow`）
- 更新 `[gtk]` 段的 `accent` 为新主题高亮色（HEX 格式，如 `#FF9800`）
- 更新 `[effect]` 段的特效设置（如需要）
- 更新 `[wallpaper]` 段的 `wallPaperPath`（如需要）
- 更新 `[xdg]` 段的 `soundThemeName`

### 步骤 4：生成壁纸

- 根据用户确认的壁纸风格，生成全新的要有质感的壁纸图片
- 壁纸必须与主题的色系、风格、元素相呼应
- 生成后**必须先打开图片检查效果**，确认无异常
- 将壁纸拷贝到主题目录，并缩放生成 `preview.png`（1640×1080）、`v11-preview.png`（1640×1080）、`xcedu-preview.png`（1920×1080）

### 步骤 5：生成 CSS 文件（严格遵循铁律）

- 读取参考文件 `Light-Seeking/kdefault-light.css` 和 `kdefault-dark.css`
- 以参考文件为模板，用 `sed` 将旧高亮色替换为新高亮色
- **禁止从零手写 CSS**
- 用 `diff` 验证只有颜色值不同

**⚠️ 注意**：CSS 中的 `--kbrand1` ~ `--kbrand9` 以及 `--kbrand-normal`、`--kbrand-hover`、`--kbrand-click`、`--kbrand-disable`、`--kbrand-focus` 等字段**不会被主题框架实际使用**（高亮色由 `globaltheme.conf` 统一管理，状态色由框架自动计算）。如果新主题需要与现有主题产生**除高亮色以外的视觉差异**，应调整其他 DT 字段。

**⚠️ CSS 生成时必须适配的 DesignToken.md 清单**

**尤其主要DesignToken.md 第三部分：填充/背景/容器的所有 DT 字段，跟填充、背景、容器等相关的颜色DT都必须根据新主题的特性进行适配修改**，不能只改其中几个就认为完成。修改前必须先打开 `DesignToken.md` 定位到第三部分，逐项对照修改，每改完一个划掉一个。

| 分类 | 必须适配的 DT 字段 |
|------|------|
| **容器背景** | `kcontain-general-normal`、`kcontain-general-inactive`、`kcontain-secondary-normal`、`kcontain-secondary-inactive`、`kcontain-hover`、`kcontain-click`、`kmenu` |
| **组件背景** | `kcomponent-normal`、`kcomponent-hover`、`kcomponent-click`、`kcomponent-disable` |
| **透明容器** | `kcontain-general-alpha-normal`、`kcontain-secondary-alpha-normal`、`kcontain-alpha-hover`、`kcontain-alpha-click` |
| **透明组件** | `kcomponent-alpha-normal`、`kcomponent-alpha-hover`、`kcomponent-alpha-click`、`kcomponent-alpha-disable` |
| **遮罩/毛玻璃** | `kmodalmask`、毛玻璃窗口相关 |
| **选中态** | `kcomponent-selected-normal`、`kcomponent-selected-hover`、`kcomponent-selected-click`、`kcomponent-selected-disable` |
| **透明选中态** | `kcomponent-selected-alpha-normal`、`kcomponent-selected-alpha-hover`、`kcomponent-selected-alpha-click`、`kcomponent-selected-alpha-disable` |
| **输入框背景** | `kcomponent-input`、`kcomponent-input-alpha` |
| **任务栏底色** | `kpanel` |
| **中性色/灰度** | `kwhite`、`kgray-0` ~ `kgray-17`、`kblack` |
| **透明度色阶** | `kgray-alpha0` ~ `kgray-alpha13` |
| **功能色** | `korange1`、`kred1`、`kgreen1`、`kerror-*`、`kwarning-*`、`ksuccess-*` |
| **按钮色** | `button-*`、`dark-*`、`light-*`、`mid-*`、`midlight-*`、`norole-*` |
| **其他背景** | `shadow-*`、`link-*`、`linkvisited-*`、`alternatebase-*`、`base-*`、`tooltipbase-*`、`window-*` |

**适配原则**：
- 科技/冷色调主题：灰度色偏冷蓝灰、容器背景偏冷白
- 温暖主题：灰度色偏暖黄灰、容器背景偏暖白
- 深色主题：整体色调更深，透明度更高
- 每个字段的值都应与主题的整体风格协调统一

**铁律：以上清单中的 DT 字段都必须根据新主题特性进行适配，不能只改其中几个就认为完成。这是 CSS 生成的核心要求，不是可选项。**

### 步骤 6：转换 QML 文件

```bash
cd references/globaltheme && bash dtConvert.sh /path/to/NewTheme/k[theme]-light.css && bash dtConvert.sh /path/to/NewTheme/k[theme]-dark.css
```

### 步骤 7：创建光标主题（可选）

**根据用户在 1.6 节的选择，执行以下三种方案之一：**

| 方案 | 操作 |
|------|------|
| **使用现有光标主题** | 跳过此步骤，在 theme.conf 的 `[xdg]` 段配置已有的光标主题名（如 `dark-sense`、`blue-crystal`） |
| **参考模板生成** | 以系统已有光标主题（如 `dark-sense`）为模板，用 Python 脚本替换颜色生成新光标，**光标颜色默认使用新全局主题的高亮色** |
| **从 0 创建全新光标** | 自定义光标形状和颜色，逐文件设计生成（耗时较长） |

**参考模板生成流程**：
1. 在 `references/cursor/` 下创建新光标主题文件夹
2. 创建 `index.theme` 配置文件
3. 使用 `scripts/generate_cursor.py` 脚本，基于参考光标修改颜色（配置 `FILL_COLOR` 和 `BORDER_COLOR`）
4. 验证生成的光标文件数量和格式

**详细步骤见第三部分：光标主题**

### 步骤 8：注册主题色到 globaltheme.conf

**⚠️ 新增主题必须在 `globaltheme.conf` 中注册高亮色，系统设置中心才会显示该主题色。**

`globaltheme.conf` 位于 `references/globaltheme/globaltheme.conf`，是所有主题共享的全局颜色注册表。

**操作流程**：

1. 查看当前已注册的最大 kbrand 编号：
   ```bash
   grep -oP 'kbrand\d+' references/globaltheme/globaltheme.conf | sort -t'd' -k2 -n | tail -1
   ```

2. 在 `[theme-color]` section 内，紧跟最后一个 kbrand 后面添加新主题色（如 kbrand13）：
   ```ini
   kbrand13="74,144,217,1"
   ```

3. 为**所有语言区块**添加对应翻译（当前支持 11 种语言）：
   - `kbrand13[zh_CN]=...`
   - `kbrand13[en_US]=...`
   - `kbrand13[zh_HK]=...`
   - `kbrand13[kk_KZ]=...`
   - `kbrand13[ky_KG]=...`
   - `kbrand13[mn_MN]=...`
   - `kbrand13[bo_CN]=...`
   - `kbrand13[ug_CN]=...`
   - `kbrand13[vi_VN]=...`
   - `kbrand13[ms_MY]=...`
   - `kbrand13[th_TH]=...`

**⚠️ 注意事项**：
- 高亮色值必须放在 `[theme-color]` section 内，不能脱离区块
- 翻译必须放在各自语言区块内（紧跟该语言的上一个 kbrand 翻译后面），不能全部堆在文件末尾
- 每新增一个高亮色，必须为所有语言区块添加翻译，不能遗漏
- **只能增不能减**，不能删除已有的高亮色

### 步骤 9：验证清单（创建完成后必须逐项检查）

- [ ] CSS 文件行数与参考文件一致（212 行）
- [ ] CSS 文件选择器为 `body`（不是 `:root`）
- [ ] CSS 字段名全部为小写加连字符格式（如 `--kbrand1`）
- [ ] `diff` 对比确认只有颜色值不同
- [ ] QML 文件已生成且格式正确（import 语句、DtThemeDefinition 结构一致）
- [ ] theme.conf 的 `widgetThemeName` 与 CSS 文件名中间部分匹配
- [ ] theme.conf 的 `accentRole` 与 CSS 中 `--kbrand1` 的 RGB 值一致
- [ ] 确认需要差异化的视觉元素已通过调整**非 kbrand 类 DT** 实现
- [ ] 如创建了新光标主题，确认光标文件已生成且数量正确（约 134 个）

### 步骤 10：安装到系统（⚠️ 必须执行，不可跳过）

**主题创建完成后，必须立即执行本步骤将文件同步到系统目录，否则主题无法使用。**

**⚠️ 铁律：工作区修改 ≠ 系统生效。不要凭记忆分步执行，必须完整运行以下脚本。**

#### 完整同步清单

| 工作区文件 | 系统目标路径 | 说明 |
|-----------|-------------|------|
| `references/globaltheme/主题名/` 整个文件夹 | `/usr/share/config/globaltheme/主题名/` | **必须递归拷贝整个文件夹** |
| `references/globaltheme/主题名/k[theme]-light.css` | `/usr/share/config/themeconfig/token/` | CSS 文件 |
| `references/globaltheme/主题名/k[theme]-dark.css` | `/usr/share/config/themeconfig/token/` | CSS 文件 |
| `references/globaltheme/主题名/k[theme]Light.qml` | `/usr/share/config/themeconfig/token/` | QML 文件 |
| `references/globaltheme/主题名/k[theme]Dark.qml` | `/usr/share/config/themeconfig/token/` | QML 文件 |
| `references/cursor/新光标主题名/` 整个文件夹 | `/usr/share/icons/新光标主题名/` | 光标主题文件（如创建了新光标） |
| 壁纸文件 | `/usr/share/backgrounds/` | 路径需与 theme.conf 中 `wallPaperPath` 一致 |
| `references/globaltheme/globaltheme.conf` | `/usr/share/config/globaltheme/` | 全局配置 |

#### 一键同步脚本（替换变量后直接运行）

```bash
# ===== 修改变量 =====
THEME_NAME="主题文件夹名称"          # 必须与 references/globaltheme/ 下的文件夹名完全一致，如 SpiderHero
WIDGET_NAME="控件主题标识"           # 对应 theme.conf [qt] 段的 widgetThemeName 值，如 spiderhero
WALLPAPER="壁纸文件名"              # 主题目录下的壁纸文件名，如 spiderhero-wallpaper.jpg

# ===== 执行同步（不可跳过任何一行）=====
# 1. 删除旧目录（避免 cp -rf 嵌套问题）
sudo rm -rf /usr/share/config/globaltheme/${THEME_NAME}/

# 2. 拷贝整个主题文件夹到系统目录
sudo cp -rf references/globaltheme/${THEME_NAME}/ /usr/share/config/globaltheme/${THEME_NAME}/

# 3. 清理 globaltheme 目录里不该有的 CSS/QML（这些文件只应存在于 token 目录）
sudo rm -f /usr/share/config/globaltheme/${THEME_NAME}/k${WIDGET_NAME}-*.css /usr/share/config/globaltheme/${THEME_NAME}/k${WIDGET_NAME}*.qml

# 4. 拷贝 CSS 和 QML 到 token 目录（⚠️ 最容易遗漏的步骤，必须执行）
sudo cp -f references/globaltheme/${THEME_NAME}/k${WIDGET_NAME}-light.css /usr/share/config/themeconfig/token/
sudo cp -f references/globaltheme/${THEME_NAME}/k${WIDGET_NAME}-dark.css /usr/share/config/themeconfig/token/
sudo cp -f references/globaltheme/${THEME_NAME}/k${WIDGET_NAME}Light.qml /usr/share/config/themeconfig/token/
sudo cp -f references/globaltheme/${THEME_NAME}/k${WIDGET_NAME}Dark.qml /usr/share/config/themeconfig/token/

# 5. 拷贝壁纸到系统壁纸目录
sudo cp -f references/globaltheme/${THEME_NAME}/${WALLPAPER} /usr/share/backgrounds/${WALLPAPER}

# 6. 如创建了新光标主题，拷贝到系统图标目录（未创建则跳过）
# sudo cp -rf references/cursor/光标主题名/ /usr/share/icons/光标主题名/

# 7. 拷贝 globaltheme.conf（如修改了全局颜色注册表）
sudo cp -f references/globaltheme/globaltheme.conf /usr/share/config/globaltheme/
```

#### 同步后自检（必须执行并展示结果）

```bash
# 验证 Token 目录（必须输出 4 个文件：light.css, dark.css, Light.qml, Dark.qml）
echo "=== 验证 Token 目录 ==="
ls /usr/share/config/themeconfig/token/ | grep ${THEME_NAME}
TOKEN_COUNT=$(ls /usr/share/config/themeconfig/token/ | grep ${THEME_NAME} | wc -l)
if [ "$TOKEN_COUNT" -lt 4 ]; then
    echo "❌ Token 目录文件不足 4 个（当前 $TOKEN_COUNT），安装失败，必须重新拷贝 CSS/QML！"
    exit 1
fi
echo "✅ Token 目录验证通过（$TOKEN_COUNT 个文件）"

# 验证主题目录
echo "=== 验证主题目录 ==="
ls -lh /usr/share/config/globaltheme/${THEME_NAME}/

# 验证壁纸
echo "=== 验证壁纸 ==="
ls -lh /usr/share/backgrounds/${WALLPAPER}

# 验证 theme.conf 壁纸路径
echo "=== 验证壁纸路径配置 ==="
grep wallPaperPath /usr/share/config/globaltheme/${THEME_NAME}/theme.conf
```

**如果 Token 目录下少于 4 个文件，视为安装失败，必须重新拷贝。不能跳过验证直接告诉用户"安装完成"。**

#### 同步操作常见错误

**错误 1：sudo 密码不能猜**
- 需要 sudo 时，**直接向用户询问密码**，不要凭空猜测

**错误 2：`cp -rf` 嵌套文件夹问题**
- 目标目录已存在同名文件夹时，`cp -rf` 会把文件拷贝到嵌套子目录下
- 正确做法：先 `rm -rf` 删除旧目录，再 `cp -rf` 拷贝

**错误 3：CSS/QML 文件不应放入 globaltheme 目录**
- CSS/QML 文件应该**只**在 `/usr/share/config/themeconfig/token/` 下
- 拷贝主题文件夹后，必须清理掉 globaltheme 目录里不该有的 CSS/QML 文件

**错误 4：修改 CSS 后忘记同步到系统**
- **每次修改 CSS 文件后，必须立即同步到系统目录，不能等用户提醒**

**错误 5：遗漏 token 目录的 CSS/QML 拷贝**
- **这是最常见的同步错误！** 只拷贝了主题文件夹，忘记把 CSS/QML 单独拷贝到 `/usr/share/config/themeconfig/token/`
- **铁律：一键同步脚本必须完整运行，不可跳过任何一行**

## 5. 应用主题（gsettings 命令）

使用 gsettings 命令应用和测试新主题。

### gsettings 参数映射表

| gsettings key | 对应 theme.conf 字段 | 说明 |
|---------------|---------------------|------|
| `style-name` | `[color-schemes] defaultLightDarkMode` | `ukui-light`（浅色）或 `ukui-dark`（深色） |
| `widget-theme-name` | `[qt] widgetThemeName` | 必须与 CSS 文件名中间部分一致（如 `default`、`fashion`、`orangeglow`） |
| `icon-theme-name` | `[xdg] iconThemeName` | 图标主题名 |
| `theme-color` | `[qt] accentRole` | 强调色，格式 `R,G,B,A`（无引号） |
| `cursor-theme` | `[xdg] cursorThemeName` | 光标主题名（通过 `org.ukui.peripherals-mouse` schema） |

### 命令示例

应用浅色主题：
```bash
gsettings set org.ukui.style style-name "ukui-light" && \
gsettings set org.ukui.style icon-theme-name "ukui-icon-theme-default" && \
gsettings set org.ukui.style widget-theme-name "default" && \
gsettings set org.ukui.style theme-color "55,144,250,1" && \
gsettings set org.ukui.peripherals-mouse cursor-theme "dark-sense"
```

应用深色主题：
```bash
gsettings set org.ukui.style style-name "ukui-dark" && \
gsettings set org.ukui.style icon-theme-name "ukui-icon-theme-fashion" && \
gsettings set org.ukui.style widget-theme-name "fashion" && \
gsettings set org.ukui.style theme-color "120,115,245,1" && \
gsettings set org.ukui.peripherals-mouse cursor-theme "DMZ-White"
```

**⚠️ 注意**：`style-name` 的可选值为 `ukui-light`、`ukui-dark`、`ukui-default`，不是 `default-light`。

---

# 第二部分：主题目录结构与配置文件详解

> 本部分详细讲解主题目录中各文件的格式和内容，供创建主题时参考。

## 目录结构

主题位于 `references/globaltheme/` 目录下，每个主题有自己的文件夹：

- `HeYin/` - 默认深色主题，传统深色主题（和印）
- `Light-Seeking/` - 默认浅色主题，蓝色强调色（寻光）

这两个是系统的默认主题配置，即出厂的时候就有的。新增的主题也需要放在这个目录下。

每个主题文件夹包含：
- `preview.png`, `v11-preview.png` - 1640*1080 桌面预览图片（内容相同），当主题壁纸更新时，这两个图片也要更新，保持跟壁纸一致
- `xcedu-preview.png` - 1920*1080 教育版本预览图片
- 还可以生成一张 1920*1080 的壁纸（.jpg）到这个目录，文件名字可以结合当前主题名字，一套主题不管是深色还是浅色只需要一个壁纸不需要分深浅，且需要跟 `preview.png`, `v11-preview.png` 内容相同，后续拷贝到 `/usr/share/backgrounds/` 里面，文件名与 `wallPaperPath` 字段对应上则切换主题时默认壁纸切换到这个图片
- `k[theme]-light.css` - 浅色主题 DesignToken 配置文件
- `k[theme]-dark.css` - 深色主题 DesignToken 配置文件
- `theme.yaml` - 主题元数据和配置 schema（每个主题都一样）
- `theme.conf` - 实际主题配置值

## theme.conf

包含主题的实际配置值：

### [generic] 主题标识和本地化

```
Name[zh_CN]=寻光
Name[bo_CN]=འོད་ཟེར་འཚོལ་བ།
Name[en_US]=Light-Seeking
# ... 其他语言
```
`Name[**]` 字段对应各语言显示的主题名称。

### [color-schemes] 颜色方案设置

```
defaultLightDarkMode=light    # 默认模式：light 或 dark
supportLightDarkMode=true     # 是否支持深浅主题切换
```

### [effect] 特效配置

```
animationDuration=150         # 动画时长（毫秒）
blurEnabled=true              # 启用窗口模糊
supportAnimation=true         # 支持动画
supportBlur=true              # 支持模糊效果
supportTransparency=true      # 支持透明度
transparencyBlur=65           # 有模糊时的透明度
transparencyNoBlur=90         # 无模糊时的透明度
windowRadius="12,8"           # 窗口圆角
```

### [gtk] GTK 应用配置

```
accent=#3790FA                # GTK 高亮色
darkThemeName=ukui-black      # 深色 GTK 主题名
lightThemeName=ukui-white     # 浅色 GTK 主题名
themeName=ukui-white          # 默认 GTK 主题名
```

### [qt] Qt 应用配置

```
accentRole="55,144,250,1"     # Qt 高亮色（RGBA 格式）
darkThemeName=ukui-dark       # 深色 Qt 主题名
lightThemeName=ukui-light     # 浅色 Qt 主题名
widgetThemeName=default       # Qt 控件主题名
```

**重要**: `widgetThemeName` 字段决定了 DesignToken CSS 文件名的中间部分（k[widgetThemeName]-light.css 和 k[widgetThemeName]-dark.css）。

### [wallpaper] 桌面壁纸设置

```
wallPaperPath=/usr/share/backgrounds/ubuntukylin-default-settings.jpg
```

### [xdg] 系统级 XDG 设置

```
cursorThemeName=dark-sense        # 光标主题
iconThemeName=ukui-icon-theme-default # 图标主题
soundThemeName=Light-Seeking      # 声音主题
```

## theme.yaml

定义主题配置的 schema 和默认值。YAML 结构按以下 sections 组织：
- color-schemes
- effect
- generic
- gtk
- qt
- wallpaper
- xdg

每个 section 包含带 `_type` 和 `default` 值的 `keys`。

## DesignToken CSS 文件 (k[theme]-light.css/k[theme]-dark.css)

这些 CSS 文件包含控制 UI 组件视觉外观的 DesignToken 定义。配置文件里字段的基本信息放在 `DesignToken.md` 文件中。

### 文件命名规范

- 必须以 "k" 开头（如 kdefault-light.css, kfashion-light.css）
- 浅色主题以 "-light.css" 结束
- 深色主题以 "-dark.css" 结束
- 中间部分对应 theme.conf [qt] 下的 widgetThemeName 字段
- 例如：和印主题使用 kfashion-light.css 和 kfashion-dark.css
- 寻光主题使用 kdefault-light.css 和 kdefault-dark.css

### 内容结构

包含各种 DesignToken 变量（全部使用小写加连字符的命名方式，如 `--kbrand1`、`--kgray-0`、`--kradius-normal` 等）。

**⚠️ 重要：以下字段名仅为分类说明，实际字段名全部为小写格式（如 `--kradius-normal` 而非 `KRadius-Normal`）。**

**禁止凭空编造字段名。** 必须先从参考文件中读取实际存在的字段，再进行修改。

分类说明：
- 圆角定义：`--kradius-normal`、`--kradius-max`、`--kradius-min`、`--kradius-menu`、`--kradius-window`
- 字体/文本样式：`--text-min`、`--text-normal`、`--title-small`、`--title-medium`、`--title-large`
- 背景/填充颜色：`--kcontain-general-normal`、`--kcomponent-normal`、`--kgray-0` ~ `--kgray-17`
- 描边/边框定义：`--kline-normal`、`--kline-component-normal`、`--kdivider`
- 阴影效果：`--kshadow-primary-active`、`--kshadow-secondary-active`、`--kshadow-menu`
- 品牌高亮色：`--kbrand1` ~ `--kbrand9`，以及 `--kbrand-normal`、`--kbrand-hover`、`--kbrand-click`、`--kbrand-disable`、`--kbrand-focus`
- 字体颜色：`--kfont-primary`、`--kfont-secondary`、`--kfont-strong`、`--kfont-white` 等

**⚠️ 重要：kbrand 相关 DT 说明**

`--kbrand1` ~ `--kbrand9` 等 kbrand 开头的 DT 字段**仅作为参考/模板值存在**，最终不会被主题框架使用。高亮色的实际配置全部在 `globaltheme.conf` 的 `[theme-color]` section 中管理。

此外，`--kbrand-normal`、`--kbrand-hover`、`--kbrand-click`、`--kbrand-disable`、`--kbrand-focus` 这些状态色**会被主题框架代码根据规则自动计算覆盖**，在 CSS 中修改它们的值是无效的。

**如果新主题需要与现有主题产生除高亮色以外的视觉差异，应该调整其他 DT 字段**（如 `--kgray-*` 灰度色系、`--kcontain-*` 背景色、`--kfont-*` 字体色、`--kradius-*` 圆角、`--kshadow-*` 阴影等），调整 kbrand 相关的字段不会产生实际效果。

### ⚠️ CSS 生成铁律（必须遵守）

**禁止凭空编造 CSS 字段名、值或格式。** 这是最常见的错误来源。

**标准流程（必须按顺序执行）：**

1. **第一步：读取参考文件**
   - 浅色主题：读取 `references/globaltheme/Light-Seeking/kdefault-light.css`
   - 深色主题：读取 `references/globaltheme/Light-Seeking/kdefault-dark.css`
   - 如果用户的 widgetThemeName 不是 "default"，则读取 `HeYin/kfashion-light.css` 和 `HeYin/kfashion-dark.css`

2. **第二步：以参考文件为模板生成新 CSS**
   - **必须**以参考文件的完整内容为起点
   - **禁止**从零开始手写 CSS
   - **禁止**自己编造字段名格式（如 `--KRadius-Normal`、`--KGray-0` 等大写格式都是错误的，正确格式为小写加连字符，如 `--kradius-normal`、`--kgray-0`）
   - **禁止**自己编造字段值格式
   - **允许修改的内容**：
     - **value 值**：可以修改 value 的值，但**修改后的 value 格式必须严格参考参考文件中同类 value 的格式**（见下方格式规则）
   - **以下绝对禁止修改**：
     - **key（字段名）绝对禁止修改**：必须与参考文件完全一致，包括大小写、连字符、顺序，一个字符都不能改
     - **字段顺序绝对禁止修改**：必须与参考文件完全一致
     - **选择器绝对禁止修改**：必须为 `body`
   - 推荐使用 `sed` 命令进行批量替换，确保字段名、格式、顺序完全一致

3. **第三步：验证**
   - 用 `diff` 对比新 CSS 和参考 CSS，确认**结构完全一致**（字段名、顺序、选择器相同）
   - 确认行数相同（参考文件为 212 行）
   - 确认选择器为 `body`（不是 `:root`）
   - 确认字段命名格式为小写加连字符（如 `--kbrand1`）

### CSS 文件格式要求

**生成的 CSS 文件里的 DT 字段必须不能少于 Light-Seeking 里 kdefault-light.css 的字段。**

Value 的格式需要保持一致：

1. **变量引用**: 可以是 `var(**)` 引用其他变量

2. **颜色表示**: 类似 `rgba(0, 0, 0, 1)`

3. **渐变格式**: `linear-gradient(rgba(0, 0, 0, 0.2)), rgba(55, 144, 250, 1)`
   - 最后 `rgba(55, 144, 250, 1)` 是基色
   - 第一个 `rgba(0, 0, 0, 0.2)` 与基色叠加成为渐变颜色

4. **数值格式**: 类似 `6px` 格式要保持一致，值可以变化

5. **多值格式**: 类似 `0px 4px 20px 0px rgba(0, 0, 0, 0.2)` 格式要保持一致，只能变值

6. **字体格式**: 类似 `400 12px "noto sans cjk sc"` 只能变值

#### ⚠️ 状态色递进规则（normal → hover → click）

**以 default 主题（Light-Seeking）中的递进关系为标准。** 新主题的具体颜色值可以根据主题风格调整，但**递进规则必须与 default 保持一致**。

**核心原则**：`normal` 为基础色，`hover` 轻微变化，`click` 比 hover 变化更重。

---

**1. 组件/容器类 DT**（通过 kgray 灰度色阶实现）

default 主题中的递进模式：

| 字段组 | 浅色主题 kgray 索引递进 | 深色主题 kgray 索引递进 |
|--------|----------------------|----------------------|
| `kcomponent` | normal(6) → hover(7) → click(10) | normal(6) → hover(7) → click(10) |
| `kcomponent-selected` | normal(6) → hover(7) → click(10) | normal(6) → hover(7) → click(10) |
| `kcontain` | hover(3) → click(4) | hover(3) → click(4) |
| `kcontain-alpha` | hover(alpha1) → click(alpha2) | hover(alpha1) → click(alpha2) |
| `kcomponent-alpha` | normal(alpha3) → hover(alpha4) → click(alpha6) | normal(alpha3) → hover(alpha4) → click(alpha6) |
| `kcomponent-selected-alpha` | normal(alpha3) → hover(alpha4) → click(alpha6) | normal(alpha3) → hover(alpha4) → click(alpha6) |

**递进规则（必须遵守）**：
- **kgray 索引递进方向**：normal → hover → click，索引号**递增**
  - 浅色主题：索引递增 = 颜色从白往灰变，越来越暗
  - 深色主题：索引递增 = 颜色从深灰往浅灰变，越来越亮
  - 新主题可以使用不同的起始索引，但**递进方向必须一致**（normal < hover < click）
- **kgray-alpha 递进方向**：normal → hover → click，alpha 值**递增**（透明度增加）
  - 深浅主题递进方向**相同**
  - 新主题可以使用不同的起始 alpha，但**递进方向必须一致**

---

**2. 功能色 DT**（通过 linear-gradient 叠加层实现）

default 主题中的递进模式：

| 字段组 | hover 叠加参数 | click 叠加参数 |
|--------|--------------|--------------|
| `kbrand-*` | `linear-gradient(rgba(0,0,0,0.05)), <基色>` | `linear-gradient(rgba(0,0,0,0.2)), <基色>` |
| `kerror-*` | `linear-gradient(rgba(0,0,0,0.05)), <基色>` | `linear-gradient(rgba(0,0,0,0.2)), <基色>` |
| `ksuccess-*` | `linear-gradient(rgba(0,0,0,0.05)), <基色>` | `linear-gradient(rgba(0,0,0,0.2)), <基色>` |
| `kwarning-*` | `linear-gradient(rgba(0,0,0,0.05)), <基色>` | `linear-gradient(rgba(0,0,0,0.2)), <基色>` |

**递进规则（必须遵守）**：
- hover 的叠加透明度**必须小于** click 的叠加透明度
- default 使用 0.05（hover）和 0.2（click），新主题**可以调整具体数值**，但必须保持 **hover < click** 的关系
- **深浅主题使用相同的叠加规则**，都是叠加黑色
- 基色 `<基色>` 根据新主题的高亮色调整

---

**3. 无 hover/click 变化的状态色**

以下字段在 default 主题中 hover 和 click 与 normal 保持一致（无变化），新主题也应保持此模式：

| 字段组 | 说明 |
|--------|------|
| `window-*` | active/inactive 与 normal 一致 |
| `button-*` | active/inactive 与 normal 一致 |
| `midlight-*` | 只有 active/disable/inactive |
| `mid-*` | 只有 active/disable/inactive |
| `norole-*` | 只有 active/disable/inactive |
| `dark-*` | active/inactive 与 normal 一致 |
| `light-*` | active/inactive 与 normal 一致 |

---

**生成新主题时的铁律**：
- 组件/容器类的 normal → hover → click 必须保持与 default 主题**相同的 kgray 索引递进关系**（索引递增）
- 功能色的 hover/click 必须保持与 default 主题**相同的叠加关系**（hover 叠加量 < click 叠加量）
- 透明度类的 normal → hover → click 必须保持与 default 主题**相同的 kgray-alpha 索引递进关系**（索引递增）
- **具体颜色值可以根据新主题风格调整**，但递进关系模式不能变

## CSS 转 QML 文件

新增主题的 CSS 文件需要转换为 QML 文件才能被系统正确识别和使用。

### dtConvert.sh 转换脚本

`references/globaltheme/` 目录下的 `dtConvert.sh` 脚本用于将 CSS 文件转换为 QML 文件。

**使用方法**：
```bash
# 对单个 CSS 文件进行转换
./dtConvert.sh /path/to/kvintage-light.css
```

**转换规则**：
- CSS 文件名转换为 QML 文件名时，会将 `-light.css` 转为 `Light.qml`，`-dark.css` 转为 `Dark.qml`
- 例如：`kvintage-light.css` → `kvintageLight.qml`，`kvintage-dark.css` → `kvintageDark.qml`
- CSS 中的变量命名会转为驼峰命名（如 `kgray-0` → `kGray0`）
- `rgba()` 颜色值会转换为 `Qt.rgba()` 格式，且数值会除以 255

### QML 文件格式要求

**生成的 QML 文件格式必须与寻光（Light-Seeking）和和印（HeYin）主题的 QML 格式保持一致。**

QML 文件结构参考：
```qml
import QtQml 2.15
import QtQuick 2.15
import org.ukui.quick.platform 1.0
DtThemeDefinition {
    id: dtTheme
    property color alternateBaseActive: kGray2
    property color alternateBaseDisable: kGray2
    ...
    property color kBrand1: Qt.rgba(114/255, 47/255, 55/255, 1)
    property var kBrandClick : GradientColor {
        gradientDeg : 0
        gradientStart : Qt.rgba(0/255, 0/255, 0/255, 0.2)
        gradientEnd : Qt.rgba(0/255, 0/255, 0/255, 0.2)
        gradientBackground : Qt.rgba(114/255, 47/255, 55/255, 1)
    }
    ...
}
```

**格式一致性要求**：
- QML 文件的头部 import 语句必须一致
- `DtThemeDefinition` 结构必须一致
- 所有 property 的命名和顺序必须与参考 QML 一致
- `GradientColor` 和 `ShadowData` 结构必须与参考格式一致
- 颜色值格式 `Qt.rgba(R/255, G/255, B/255, A)` 必须一致

**参考文件**：
- `Light-Seeking/kdefaultLight.qml` - 浅色主题 QML 参考格式
- `Light-Seeking/kdefaultDark.qml` - 深色主题 QML 参考格式
- `HeYin/kfashionLight.qml` - 和印浅色主题 QML 参考格式
- `HeYin/kfashionDark.qml` - 和印深色主题 QML 参考格式

### QML 文件安装路径

转换后的 QML 文件会安装到：
```
/usr/share/config/themeconfig/token/
```

### 新增主题时的操作步骤

1. 创建 CSS 文件（`k[theme]-light.css` 和 `k[theme]-dark.css`）
2. 使用 `dtConvert.sh` 脚本转换生成对应的 QML 文件
3. 确保 QML 文件与 CSS 文件在同一目录
4. **对比检查生成的 QML 文件格式是否与参考 QML 格式一致**
5. 编译安装时，QML 文件会被安装到系统目录
6. 新增主题的高亮色要修改记录到全局主题globaltheme.conf配置中

**注意**：
- 如果不转换 QML 文件，主题无法正确加载
- 如果 QML 文件格式不一致，可能导致主题加载失败或显示异常

## 全局配置文件 (globaltheme.conf)

`globaltheme` 目录下的 `globaltheme.conf` 是一个全局配置文件，对所有主题都生效。主要包含系统配置的高亮色及对应语言的翻译。

### ⚠️ 修改 globaltheme.conf 的注意事项（常见错误）

**在修改此文件时，务必避免以下错误：**

1. **高亮色值必须放在 `[theme-color]` section 内**
   - ❌ 错误：把 `kbrand12="255,152,0,1"` 放在文件末尾，脱离 `[theme-color]` 区块
   - ✅ 正确：紧跟在最后一个 kbrand（如 kbrand11）后面，在 `[theme-color]` 区块内

2. **所有语言的翻译必须补全，不能遗漏**
   - ❌ 错误：只加了中文、英文、繁体翻译，漏了其他语言
   - ✅ 正确：globaltheme.conf 有多少种语言区块，就要为新增的高亮色添加对应数量的翻译
   - 当前支持的语言：zh_CN、en_US、zh_HK、kk_KZ、ky_KG、mn_MN、bo_CN、ug_CN、vi_VN、ms_MY、th_TH

3. **翻译必须放在各自语言区块内**
   - ❌ 错误：把所有 kbrand12 翻译统一放在文件末尾
   - ✅ 正确：`kbrand12[zh_CN]=炽橙` 放在中文区块 kbrand11[zh_CN] 后面，`kbrand12[en_US]=blazeOrange` 放在英文区块 kbrand11[en_US] 后面，以此类推

4. **修改后必须拷贝到系统目录**
   - ❌ 错误：只修改了 workspace 里的 globaltheme.conf，忘记拷贝到系统目录
   - ✅ 正确：修改完成后执行 `sudo cp references/globaltheme/globaltheme.conf /usr/share/config/globaltheme/`

### [theme-color] 高亮色配置

目前已有 `kbrand1` - `kbrand9` 九个高亮色。

**新增高亮色规则**：
- 可以新增 `kbrand10`、`kbrand11` 等，依次往后添加
- **只能增不能减**，不能删除已有的高亮色
- 新增高亮色的值格式要与 `kbrand1-9` 保持一致（RGBA 格式）
- **新增高亮色值必须紧跟在最后一个 kbrand 后面，在 `[theme-color]` section 内**

### 新增高亮色翻译规则

- 每新增一个高亮色，必须为**所有语言区块**添加对应翻译
- 翻译 key 格式：`kbrandN[语言代码]=翻译值`
- 翻译必须插入到对应语言区块中 `kbrand(N-1)` 翻译和 `bigRadius` 翻译之间
- **不能把所有翻译堆在文件末尾**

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

---

# 第三部分：光标主题

如果用户在新增主题的时候愿意等待创建一套光标主题，需要注意以下要点：

### 生成耗时

一套光标主题生成是比较耗时的，需要提前告知用户。

### 从零开始创建光标主题

> **实战经验参考**：在开始创建新的光标主题之前，**强烈建议先阅读** `references/cursor/LESSONS.md`（由 Totoro 龙猫光标主题从零开始创建的实战经验总结，2026-05-21），包含路径错误规避、Xcursor 二进制格式详解、PNG 生成流程、多尺寸/动画光标生成、hotspot 坐标越界处理、透明度处理等完整技术指南和失败案例记录。**任何 AI 工具需要从头创建新的光标主题时都应参考本文档**。

### 光标主题目录结构

光标主题文件放在 `references/cursor/` 目录下：

- `dark-sense/` - 默认深色风格光标主题
- `blue-crystal/` - 默认蓝色水晶风格光标主题

这两个是系统默认光标主题，用于生成新光标主题时进行参考，不要改动这两个光标主题。新的光标主题目录也放在 `references/cursor/` 下。

**⚠️ 血泪教训：光标主题必须生成在 `references/cursor/` 目录下（2026-05-21 教训记录）**

**常见错误**：把光标主题生成到项目根目录外的其他位置（如 `~/totoro-cursor-theme/` 或其他自定义路径），以为生成了就可以了，**结果文件根本不在 skill 要求的 `references/cursor/` 目录下**。

**铁律：创建光标主题时，第一步必须先确认目录路径是 `references/cursor/新主题名/`。**

**⚠️ 路径说明**：`references/cursor/` 是相对于 skill 文件所在目录的路径。不要在 skill 目录之外的位置（如 home 目录、当前工作目录等）自行创建路径。

**标准流程**：
1. **先确认目录**：`mkdir -p references/cursor/NewTheme/cursors`
2. **脚本中 BASE_DIR 必须指向** `references/cursor/NewTheme`
3. **生成完成后验证**：`ls references/cursor/NewTheme/cursors/ | wc -l` 应为 134

### 光标主题文件组成

每个光标主题目录包含：

1. **cursors/ 目录**：存放光标文件
   - 光标文件的名字必须与 `dark-sense` 和 `blue-crystal` 的光标文件名字**一模一样**
   - 光标文件的**个数也要一样**（134 个文件）
   - 不能缺少任何光标文件
   - 如果是从 0 开始生成的光标文件，常规都需要有 5 个尺寸（96px、64px、48px、32px、24px），尺寸个数需要与默认光标主题里的光标文件保持一致

2. **index.theme 文件**：
   - 内容格式与 `dark-sense` 和 `blue-crystal` 保持一致
   - 必须包含 `[Icon Theme]` 段
   - `Name` 字段：当前光标主题的名字
   - `Comment` 字段：对当前主题的简介

3. **cursor.theme 文件**：
   - 格式与 `dark-sense` 和 `blue-crystal` 保持一致
   - 必须包含 `[Icon Theme]` 段
   - `Inherits` 字段对应的值也是当前光标主题名字

### 光标文件设计要求

**内部填充与边框要有明显的颜色区别**：
- 光标文件内部填充的颜色与边框颜色要有明显区别
- 确保用户能分得清光标的形状大小
- **颜色相近会导致看不清光标**，影响使用体验

### Xcursor 文件格式说明

光标文件采用 Xcursor 格式，理解其结构对于正确生成至关重要：

```
文件结构：
┌─────────────────────────────────────┐
│ Header (16 bytes)                    │
│   - magic: "Xcur" (4 bytes)          │
│   - header_size: 16 (4 bytes)        │
│   - version: 65536 (4 bytes)         │
│   - ntoc: 目录项数量 (4 bytes)        │
├─────────────────────────────────────┤
│ TOC (ntoc * 12 bytes)                │
│   每个目录项包含：                     │
│   - type: 4294770690 (4 bytes)       │
│   - subtype: 尺寸值 (4 bytes)        │
│   - position: 数据位置 (4 bytes)      │
├─────────────────────────────────────┤
│ 图像数据块 (每块 = 36 bytes头 + 像素)  │
│   头部 36 bytes包含元数据              │
│   像素数据：size * size * 4 bytes     │
│   像素格式：BGRA (每像素4 bytes)       │
└─────────────────────────────────────┘
```

**重要参数**：
- 图像数据块头长度：36 bytes
- 像素格式：**BGRA（Blue, Green, Red, Alpha）** - 注意顺序，不是ARGB！
  - byte0 = Blue
  - byte1 = Green
  - byte2 = Red
  - byte3 = Alpha
- 常见尺寸：24, 32, 48, 64, 96
- 动画光标（wait, watch, progress 等）：包含多个帧（50帧）

**⚠️ 像素格式注意事项**：
- Xcursor 文件使用 BGRA 格式，如果误用 ARGB 格式会导致颜色错误（例如期望绿色实际显示红色）
- 正确读取：`b, g, r, a = data[i], data[i+1], data[i+2], data[i+3]`
- 正确写入：`new_data[i]=new_b, new_data[i+1]=new_g, new_data[i+2]=new_r, new_data[i+3]=new_a`

### 创建光标主题前的用户询问

在创建新的光标主题之前，需要向用户询问以下关键问题：

#### 1. 生成方式选择

| 生成方式 | 说明 | 适用场景 |
|---------|------|---------|
| **以现有主题为模板** | 以 dark-sense 或 blue-crystal 为模板，修改颜色生成新光标 | 快速生成，与系统已有光标风格统一 |
| **从 0 开始创建** | 全新创造一套光标主题，自定义所有形状和颜色 | 需要独特风格，与现有光标主题有明显差异 |

#### 2. 修改类型选择

| 修改类型 | 说明 | 适用场景 |
|---------|------|---------|
| **修改颜色** | 只改变光标的颜色，保持原有形状 | 快速生成新主题，与全局主题配色统一 |
| **修改样式** | 改变光标的形状、线条粗细等外观特征 | 需要独特的视觉风格，与众不同 |
| **同时修改** | 既改变颜色又改变样式 | 创建全新的光标设计方案 |

#### 3. 样式修改选项（如果从0开始修改样式）

| 样式选项 | 说明 | 视觉效果 |
|---------|------|---------|
| **更细的箭头** | 线条更细，更精致 | 线宽减半，适合简洁风格 |
| **更粗的箭头** | 线条更粗，更醒目 | 线宽加倍，适合高对比度场景 |
| **圆角设计** | 箭头带圆角 | 柔和过渡，适合现代风格 |
| **双箭头** | 两端都有箭头 | 用于特定缩放操作光标 |
| **直角线条** | 简洁的直角线条 | 无圆角，适合工业/技术风格 |
| **自定义形状** | 用户描述想要的形状 | 根据用户需求定制 |

#### 4. 样式修改的注意事项

**样式修改比颜色修改更复杂**：
- 修改样式需要重新设计光标形状，需要使用图像编辑工具创建 PNG 源文件
- 需要用 `xcursorgen` 工具从 PNG 生成 Xcursor 文件
- 耗时更长，需要用户提前了解

**推荐工具**：
- GIMP - 创建和编辑光标 PNG 源文件
- Inkscape - 创建矢量光标设计
- `xcursorgen` - 从 PNG 配置文件生成 Xcursor 文件

#### 5. 标准光标文件列表

无论选择颜色修改还是样式修改，需要确保生成以下所有光标文件（共134个）：

**常用光标文件**：
- `default` - 默认指针
- `pointer` - 选择指针
- `text` - 文本选择
- `cross` - 精确选择
- `move` - 移动
- `copy` - 复制
- `link` - 链接
- `top_left_corner` 等 - 边角调整
- `wait`, `watch` - 等待/加载
- `progress` - 进度指示
- `help` - 帮助指针
- `hand1`, `hand2` - 手型指针
- 其他特殊光标...

### 创建光标主题完整步骤

#### 步骤 1：创建目录结构

```bash
mkdir -p references/cursor/NewTheme/cursors
```

#### 步骤 2：创建配置文件

**index.theme**：
```
[Icon Theme]
Name=NewTheme
Name[zh_CN]=新主题
Comment=A new cursor theme
Comment[zh_CN]=一套新光标主题
```

**cursor.theme**：
```
[Icon Theme]
Inherits=NewTheme
```

#### 步骤 3：使用 Python 脚本生成光标文件

推荐使用 Python 脚本批量生成光标文件，基于参考主题修改颜色。脚本位于 `scripts/generate_cursor.py`：

```bash
# 配置好 FILL_COLOR 和 BORDER_COLOR 后运行
python scripts/generate_cursor.py
```

脚本使用说明：
1. 打开 `scripts/generate_cursor.py`
2. 修改 `FILL_COLOR`（填充颜色）和 `BORDER_COLOR`（边框颜色）为新主题的 RGB 值
3. 将脚本放在 `references/cursor/` 目录下执行，BASE_DIR 会自动定位

#### 步骤 4：验证光标文件

生成完成后，验证文件格式：

```bash
# 检查文件格式
file references/cursor/NewTheme/cursors/default
# 应输出: X11 cursor

# 检查文件数量
ls references/cursor/NewTheme/cursors/ | wc -l
# 应输出: 134
```

#### 步骤 5：预览效果

可以将光标主题安装到系统目录进行测试：

```bash
sudo cp -r references/cursor/NewTheme /usr/share/icons/

# 应用光标主题
gsettings set org.ukui.peripherals-mouse cursor-theme "NewTheme"
```

### 颜色设计建议

**填充色与边框色要有足够对比度**：
- 推荐对比度差异至少 50% 以上
- 例如：填充色亮度 > 180，边框色亮度 < 80

**常见配色方案示例**：
| 主题风格 | 填充色 (RGB) | 边框色 (RGB) |
|---------|-------------|-------------|
| 绿色主题 | (129, 199, 132) | (26, 74, 26) |
| 紫色主题 | (180, 140, 200) | (60, 40, 80) |
| 橙色主题 | (255, 180, 100) | (120, 60, 20) |
| 红色主题 | (220, 100, 100) | (100, 30, 30) |

### 光标主题安装路径

光标主题安装到系统目录：
```
/usr/share/icons/
```

安装命令示例：
```bash
sudo cp -r references/cursor/NewTheme /usr/share/icons/
```

---

# 第四部分：注意事项与最佳实践

## 血泪教训：创建新主题全流程常见错误

### 错误 1：只生成 CSS/QML，没有为新主题生成新壁纸

**错误表现**：创建新主题时只修改了 CSS 和 QML 文件，壁纸直接复用已有主题的 preview.png 缩放成 JPG，没有真正为新主题设计壁纸。

**正确做法**：
- 每个新主题必须配有**专门设计的新壁纸**
- 壁纸应与主题的色系、风格、元素相呼应
- 壁纸必须是**从零生成**的新图片，不能复用已有主题的素材

### 错误 2：CSS 文件处理敷衍，未按 DesignToken.md 全面适配

**错误表现**：
- 用户明确要求对 DesignToken.md 第三部分的填充、背景、容器相关 DT 进行全面主题适配
- 实际只改了少量几个 token，大量该改的没改
- 一开始还改错了文件（改了系统文件而不是 workspace 文件）
- 存在"差不多就行"的心态，没有逐项对照 DesignToken.md 检查

**正确做法**：
1. **必须先打开 DesignToken.md 第三部分**，列出所有需要修改的 DT 字段清单
2. 逐项对照，每改完一个划掉一个，确保**完整覆盖**
3. 修改的文件必须是 workspace 里的文件，不是系统文件
4. 改完后用 `diff` 对比确认修改范围是否符合预期

### 错误 3：改完 CSS 没有同步更新 QML

**错误表现**：CSS 和 QML 引用相同的 DesignToken，CSS 改了 token 值，但完全忘了同步更新 QML 文件。

**正确做法**：
- CSS 和 QML 是同一套 token 的两种表达形式，**改了其中一个就必须同步另一个**
- 修改 CSS 后，下一步必须执行 `dtConvert.sh` 重新生成 QML
- 或者手动对比检查 QML 中的对应值是否已更新

### 错误 4：壁纸没有放到新主题目录下，也没有更新预览图

**错误表现**：生成了壁纸但没有拷贝一份到主题目录，preview.png、v11-preview.png、xcedu-preview.png 也没有跟着壁纸更新。

**正确做法**：
- 壁纸是**源文件**，预览图是从壁纸派生的
- 生成壁纸后必须：
  1. 拷贝一份到主题目录 `references/globaltheme/主题名/`
  2. 从壁纸缩放生成 preview.png（1640×1080）
  3. 从壁纸缩放生成 v11-preview.png（1640×1080）
  4. 从壁纸缩放生成 xcedu-preview.png（1920×1080）
- **改了壁纸就必须更新所有预览图**

### 错误 5：壁纸没有生成适配当前主题的新设计

**错误表现**：套用"科技感=网格+节点"的刻板印象，没有先思考新主题应该是什么视觉风格就直接生成。

**正确做法**：
- 生成壁纸前**必须先问用户风格偏好**（干净/极简/抽象几何/纯色渐变等）
- 根据主题名称和定位设计视觉风格
- 生成后**必须先打开图片检查效果**，确认没有异常再交付

### 错误 6：壁纸出现黑色区域（自作主张加遮罩）

**错误表现**：自作主张加了底部黑色渐变遮罩（本意是让桌面图标更清晰），导致半张图变黑。

**正确做法**：
- **不要默认加用户没要求的东西**
- 如果确实需要遮罩，必须先问用户确认
- 生成后必须检查整张图片，确认没有异常区域

#### 错误 7：文件完整性缺失

**错误表现**：
- 生成主题时只创建了 `preview.png`，遗漏了 `v11-preview.png`（1640×1080）和 `xcedu-preview.png`（1920×1080）
- `theme.conf` 中 `widgetThemeName=default`，但 CSS/QML 文件名为 `ksilverwing-*`，两者不匹配

**正确做法**：
- 生成前对照 SKILL.md「目录结构」表格，列出所有必须生成的文件清单（共 10 个文件）
- 生成后逐项核对：`preview.png`、`v11-preview.png`、`xcedu-preview.png`、壁纸、2 个 CSS、2 个 QML、`theme.conf`、`theme.yaml`
- `widgetThemeName` 必须与 CSS/QML 文件名中间部分**完全一致**

#### 错误 8：同步流程不完整

**错误表现**：
- 只拷贝了主题文件夹到 `/usr/share/config/globaltheme/`，遗漏了以下步骤：
  - CSS/QML 未拷贝到 `/usr/share/config/themeconfig/token/`
  - 壁纸未拷贝到 `/usr/share/backgrounds/`
- 拷贝后没有清理 globaltheme 目录中多余的 CSS/QML 文件

**正确做法**：
- 严格按五步同步流程执行：
  1. `rm -rf` 删除旧主题目录
  2. `cp -rf` 拷贝主题文件夹到 globaltheme
  3. `rm -f` 清理 globaltheme 里多余的 `.css` 和 `.qml` 文件
  4. `cp -f` 拷贝 CSS/QML 到 `themeconfig/token/`
  5. `cp -f` 拷贝壁纸到 `backgrounds/`
- 同步后验证三个目录的文件是否正确

#### 错误 9：目录职责混淆

**错误表现**：
- globaltheme 目录（存放元数据：preview、theme.conf、theme.yaml、壁纸）
- themeconfig/token 目录（存放 DesignToken 配置：CSS、QML）
- 两个目录职责分离，不能混放文件

**正确做法**：
- 拷贝主题文件夹后，**立即清理** globaltheme 里不该有的 CSS/QML 文件
- CSS/QML 只能存在于 `/usr/share/config/themeconfig/token/` 目录

---

### 核心教训总结

| 问题类型 | 根本原因 | 改进方向 |
|---------|---------|---------|
| 壁纸缺失/复用 | 把"有壁纸文件"等同于"完成了壁纸" | 新主题必须配全新设计的壁纸 |
| CSS 敷衍 | 没有打开 DesignToken.md 逐条对照 | 先列清单，逐项修改，改完验证 |
| QML 未同步 | 不理解 CSS 和 QML 是同一套 token 的两种表达 | 改 CSS 后必须同步更新 QML |
| 预览图未更新 | 没有理清文件依赖关系（壁纸→预览图） | 壁纸改了就必须更新所有预览图 |
| 风格不匹配 | 没有先问用户偏好就生成 | 生成前先确认方向 |
| 黑色遮罩 | 自作主张加东西，生成后没自检 | 不要加用户没要求的东西，生成后必须检查 |

**铁律：创建新主题的标准流程**

1. 先问用户壁纸风格偏好，再生成壁纸
2. 生成壁纸 → 放到主题目录 → 更新所有预览图
3. 打开 DesignToken.md，列出所有需要改的 DT 清单
4. 逐项修改 CSS，每改完一个划掉一个
5. 用 `diff` 验证 CSS 修改范围
6. 用 `dtConvert.sh` 从 CSS 生成/更新 QML
7. 检查 QML 格式是否与参考一致
8. 自检壁纸效果（打开图片确认无异常）
9. 一次性规划同步流程，拷贝所有文件到系统目录
10. 验证系统目录中的文件已更新

---

## 重要注意事项

**禁止修改系统默认主题**：
- **不允许对寻光（Light-Seeking）和和印（HeYin）主题的配置进行任何修改**
- 这两个是系统出厂默认主题，必须保持原有配置
- 只能新增新主题，不能修改已有主题

**权限要求**：
- 拷贝到系统目录需要 `sudo` 权限
- 确保拷贝后的文件权限正确（通常为 root:root，755/644）

## 最佳实践

1. **工作区修改 ≠ 系统生效！任何主题的创建或更新，最后一步必须是同步到系统目录**（详见「文件同步」章节的同步清单）
2. 保持预览图片尺寸和风格一致
3. 确保所有本地化名称正确翻译
4. 如支持深浅模式，需测试两种模式
5. 验证所有引用的资源（壁纸、图标）存在
6. 保持 `theme.conf` 和 `theme.yaml` 结构一致
7. 创建 DesignToken CSS 文件时，确保包含参考主题的所有必需字段
8. 遵循 CSS 文件命名规范以确保主题正确识别
9. 使用适当的颜色方案，提供良好的对比度和可读性
10. 选择颜色和字体时考虑可访问性
11. 在不同光照条件和各种应用中充分测试主题
12. 创建光标主题时，提前告知用户耗时情况
13. **光标主题目录必须在 `references/cursor/` 下**，不要自行创建其他路径（如 `~/xxx-cursor-theme/`），路径是相对于 skill 文件所在目录
