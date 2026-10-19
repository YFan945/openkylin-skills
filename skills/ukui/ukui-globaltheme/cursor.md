# 光标设计规范总结

> 来源：W3C CSS UI 规范、MDN、Qt Xcursor 文档、freedesktop Xcursor 规范、麒麟桌面光标规范（设计师提供）

---

## 一、光标文件命名规范（关键）

不管是**从 0 设计**还是**参考现有主题修改**，光标文件名必须与标准 Xcursor 主题保持一致，否则系统无法识别。

### 1.1 标准文件名列表

`cursors/` 目录下的文件**无扩展名**，文件名即为光标功能名：

| 文件名 | 功能 |
|--------|------|
| `left_ptr` | 默认箭头 |
| `pointer` / `hand1` / `hand2` | 链接手型 |
| `xterm` / `ibeam` | 文本输入 |
| `watch` | 等待 |
| `left_ptr_watch` | 忙碌（箭头+沙漏） |
| `cross` / `crosshair` | 十字线 |
| `fleur` | 移动 |
| `crossed_circle` | 禁止 |
| `v_double_arrow` | 垂直双向调整 |
| `h_double_arrow` | 水平双向调整 |
| `bd_double_arrow` | 对角双向调整 (↘) |
| `fd_double_arrow` | 东北-西南对角调整 (↗↙) |
| `openhand` | 张开的手 (grab) |
| `closehand` | 闭合的手 (grabbing) |
| `zoom_in` | 放大 |
| `zoom_out` | 缩小 |
| `question_arrow` | 帮助 |
| `left_side` / `right_side` / `top_side` / `bottom_side` | 单向调整 |
| `size_ver` / `size_hor` / `size_bdiag` / `size_fdiag` | 双向调整 |
| `split_h` / `split_v` | 拆分面板 |
| `dnd-copy` / `dnd-link` / `dnd-move` / `dnd-no-drop` / `dnd-ask` | 拖拽操作 |
| `forbidden` / `not_allowed` | 禁止放置 |
| `all-scroll` | 全方向滚动 |
| `col-resize` / `row-resize` | 列/行调整 |
| `e-resize` / `w-resize` / `n-resize` / `s-resize` | 单向调整 |
| `ns-resize` / `ew-resize` / `nwse-resize` / `nesw-resize` | 双向调整 |
| `vertical-text` | 垂直文本 |
| `cell` | 单元格选择 |
| `context-menu` | 右键菜单 |
| `alias` | 快捷方式 |
| `copy` | 复制 |
| `move` | 移动 |
| `no-drop` | 不可放置 |
| `not-allowed` | 不允许 |
| `grab` / `grabbing` | 抓取/抓取中 |
| `zoom-in` / `zoom-out` | 缩放 |
| `help` | 帮助 |
| `progress` | 进度 |
| `wait` | 等待 |

### 1.2 别名符号链接

同一个光标功能可能有多个文件名，需要创建软链接：

```bash
ln -s left_ptr      cursors/arrow
ln -s left_ptr      cursors/top_left_arrow
ln -s pointer       cursors/hand1
ln -s pointer       cursors/hand2
ln -s text          cursors/xterm
ln -s text          cursors/ibeam
ln -s wait          cursors/watch
ln -s crosshair     cursors/cross
ln -s move          cursors/fleur
ln -s ns-resize     cursors/v_double_arrow
ln -s ew-resize     cursors/h_double_arrow
```

### 1.3 麒麟规范中的自定义光标

以下光标是麒麟新增的，文件名可自定义，但需与 Qt/GTK 调用名对应：

| 内部名 | 建议文件名 | 用途 |
|--------|-----------|------|
| x-cursor | `x-cursor` | X 形光标，画图工具 |
| dotbox | `dotbox` | 取景对焦，摄像头 |
| color-picker | `color-picker` | 取色光标 |
| pencil | `pencil` | 画笔光标 |
| kylin-move | `kylin-move` | 麒麟风格移动手 |
| screenshot-select | `screenshot-select` | 截图选区拖移 |
| right-pointer | `right-pointer` | 右侧箭头 |

---

## 二、视觉设计建议（颜色、样式）

### 2.1 颜色方案

#### 推荐配色策略

| 方案 | 说明 | 适用场景 |
|------|------|----------|
| **黑底白描边** | 主体黑色 `#1A1A1A` + 白色描边 `#FFFFFF`（1-2px） | 在浅色和深色背景下都清晰可见，最通用 |
| **白底黑描边** | 主体白色 `#FFFFFF` + 黑色描边 `#1A1A1A`（1-2px） | 偏亮色风格，适合浅色主题 |
| **纯色填充** | 使用品牌色/主题色作为主体填充色 | 需要与系统主题色统一时 |
| **双色方案** | 主体色 + 强调色（如箭头 + 红色圆点表示禁止） | 需要传达额外状态信息时 |
| **渐变色** | 轻微的线性渐变增加立体感 | 拟物风格主题 |

#### 具体颜色建议

- **主体色**：`#1A1A1A`（近黑）或 `#FFFFFF`（纯白），确保在对比背景下可见
- **描边色**：与主体色互补，白色主体用 `#000000` 描边，黑色主体用 `#FFFFFF` 描边
- **描边宽度**：1-2px（32px 画布下），保持统一
- **禁止/警告色**：`#E53935`（红色），用于 not_allowed、circle 等
- **复制/链接色**：`#1E88E5`（蓝色），用于 copy、alias 等拖拽操作指示
- **帮助色**：`#43A047`（绿色）或蓝色，用于 help 光标

#### 暗色/亮色模式适配

- **方案 A**：设计两套 PNG，通过 CSS `prefers-color-scheme` 切换
  ```css
  .cursor { cursor: url('cursor-light.png') 4 4, pointer; }
  @media (prefers-color-scheme: dark) {
    .cursor { cursor: url('cursor-dark.png') 4 4, pointer; }
  }
  ```
- **方案 B**：使用 SVG + CSS 滤镜自动反转颜色
- **方案 C**：使用黑底白描边或白底黑描边的通用方案，在两种模式下都可用

### 2.2 样式风格

#### 风格选择

| 风格 | 特点 | 代表主题 |
|------|------|----------|
| **扁平简洁** | 无阴影、无渐变，纯色块 + 描边 | Adwaita, Breeze |
| **拟物** | 带阴影、渐变，模拟真实物体 | macOS 默认光标 |
| **线性** | 仅有轮廓线，无填充或半透明填充 | 现代 Web 风格 |
| **像素风** | 像素级精度，复古风格 | 特定定制主题 |
| **品牌定制** | 融入品牌 Logo、IP 形象 | 企业定制 |

#### 统一设计规范

设计整套光标时，需保持以下一致性：

| 规范项 | 建议值 |
|--------|--------|
| **画布基准** | 32×32 px 或 48×48 px |
| **描边粗细** | 1-2 px（32px 画布），所有光标统一 |
| **圆角半径** | 2-4 px（箭头类），或 0（十字/工字类精确工具） |
| **安全边距** | 四周留 2-4 px 透明区域 |
| **阴影** | 可选，1px 模糊 + 50% 透明度，增加立体感 |
| **Alpha 透明度** | 拖拽类光标可用 70-80% 透明度 |

#### 各类光标的样式要点

**箭头类（left_ptr）**
- 主体为左上指向的箭头
- 填充 + 描边，描边 1-2px
- 箭头尖端清晰锐利

**手型类（pointer / grab / grabbing）**
- pointer：食指伸出，指向右上方或正上方
- grab：五指张开的掌心朝前的手
- grabbing：五指收拢握拳的手
- 手掌部分可填充，手指用描边勾勒

**工字类（text / vertical-text）**
- 精确的工字形（I 形），无圆角
- 上下横线 + 中间竖线
- 通常仅描边，无填充

**十字类（crosshair）**
- 精确的十字线，线条 1-2px
- 中心点为热点
- 无圆角，线条锐利

**调整大小类（resize）**
- 单向：箭头指向调整方向
- 双向：两端箭头，中间横线/竖线连接
- 对角：箭头沿对角线方向

**沙漏类（wait / busy）**
- 经典沙漏形状
- busy 为箭头 + 沙漏组合
- wait 为纯沙漏

**禁止类（not_allowed / circle）**
- 圆圈 + 斜杠（红色或主题色）
- 或与箭头组合显示

**拖拽类（copy / alias / move / no-drop）**
- 基础图形 + 状态图标（+号表示复制，链接图标表示快捷方式）
- 可使用半透明叠加效果

**工具类（pencil / color-picker / zoom）**
- 铅笔：铅笔形状，笔尖为热点
- 取色：放大镜 + 十字线或取色针
- 缩放：放大镜 + 加号/减号

**X 形（x-cursor）**
- X 形交叉线
- 适用于精确点选或擦除工具

**对焦框（dotbox）**
- 虚线方框或对焦框样式
- 用于摄像头对焦场景

### 2.3 设计优先级与分组

| 优先级 | 分组 | 包含光标 | 设计重点 |
|--------|------|---------|---------|
| **P0** | 核心 | left_ptr, pointer, text, wait, busy | 使用频率最高，需最精心设计 |
| **P1** | 拖拽 | copy, alias, move, grab, grabbing, not_allowed, circle | 需清晰传达操作意图 |
| **P2** | Resize | e/w/n/s-resize, ns/ew/nwse/nesw-resize, col/row-resize, split_h/split_v | 方向指示需明确 |
| **P3** | 工具 | crosshair, zoom_in, zoom_out, pencil, color_picker, x_cursor | 工具特征需明显 |
| **P4** | 辅助 | help, vertical_text, all_scroll, dotbox, right_pointer, screenshot_select, kylin_move | 按应用场景补充 |

---

## 三、Hotspot 坐标参考

| 光标类型 | 32×32 画布 hotspot |
|----------|-------------------|
| left_ptr (箭头) | (2, 2) 或 (4, 2) |
| pointer (手指) | (8, 2) 食指指尖 |
| text (工字) | (16, 16) 中心 |
| crosshair (十字) | (16, 16) 中心 |
| grab/grabbing (手) | 手指接触点 |
| wait/busy (沙漏) | (16, 16) 中心 |
| not_allowed (禁止) | 圆圈中心 |
| resize 类 | 箭头尖端 |
| zoom in/out | 放大镜中心 |
| pencil (画笔) | 笔尖端 |
| color_picker | 取色点 |

> 不同尺寸按比例调整 hotspot。16px 版 left_ptr 用 (1,1)，64px 版用 (4,4)。

---

## 四、尺寸输出规范

每个光标需导出以下 7 种尺寸的 PNG（带 Alpha 通道）：

| 尺寸 | 用途 |
|------|------|
| 16×16 | 低 DPI |
| 24×24 | 标准 DPI |
| 32×32 | **基准尺寸** |
| 48×48 | 高 DPI |
| 64×64 | 2x Retina |
| 96×96 | 3x Retina |
| 128×128 | 最大推荐 |

- 单个文件不超过 32KB
- 四周留 2-4px 透明安全边距
- 命名：`{cursor_name}_{size}.png`，如 `left_ptr_32.png`

---

## 五、从设计师规范提取的关键信息

### 5.1 处理类型分类

设计师在规范中标注了每类光标的处理方式：

| 处理类型 | 含义 | 涉及光标 |
|----------|------|---------|
| 同Qt函数, 同GTK函数 | 系统已有标准实现，按标准调用即可 | 大部分光标 |
| 新增函数 | 需全新自定义设计 | x-cursor, dotbox, color-picker |
| 替换图片 | 用自定义图形替换标准图标 | dnd-move（用 Drag move 替换 closed hand） |
| 同GTK函数 | 仅 GTK 有标准实现 | vertical_text, screenshot_select, zoom_in/out |
| 同Qt函数 | 仅 Qt 有标准实现 | all_scroll/size_all |

### 5.2 作用域分类

| 作用域 | 说明 |
|--------|------|
| 全局 | 系统级光标，所有应用都使用 |
| 文件管理器 | 仅在文件管理器中使用 |
| 截图/看图 | 仅在截图工具、看图应用中使用 |
| 画图 | 仅在画图应用中使用 |
| 摄像头 | 仅在摄像头应用中使用 |

### 5.3 文字链接 vs 文字按钮的光标区分

- **文字链接**：使用 pointer（手指型），点击后跳转新页面，无表单提交/下载等交互
- **文字按钮**：下载、提交等交互行为，可能弹出弹窗/表单/选项

---

## 六、Xcursor 主题打包流程（简要）

```
设计输出 PNG
    ↓
编写 xcursorgen 配置文件（.cfg）
    ↓
xcursorgen 生成二进制光标文件（无扩展名）
    ↓
创建别名符号链接（ln -s）
    ↓
编写 index.theme
    ↓
放入 ~/.local/share/icons/主题名/cursors/
    ↓
gsettings 切换主题测试
```

详细步骤见 Xcursor 主题打包相关文档。
