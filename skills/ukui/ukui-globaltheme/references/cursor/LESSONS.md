# 光标主题从零生成经验总结

> **来源**：由 Totoro（龙猫）光标主题从零开始创建的实战经验总结
> **日期**：2026-05-21
> **适用场景**：任何 AI 工具需要从头创建新的光标主题时参考本文档

---

## 一、必须避免的错误

### 1. 路径错误（最严重的错误）

**错误做法：**
- 在 `~/xxx-cursor-theme/`（home 目录下）创建项目
- 在 `~/references/cursor/`（home 目录下）创建项目
- 在当前工作目录下创建 `references/cursor/`
- 任何不在 skill 目录下的位置

**正确做法：**
- `references/cursor/` 是**相对于 skill 文件所在目录**的路径
- 正确位置：`<skill目录>/references/cursor/新主题名/`

**铁律：** 创建光标主题时，第一步先确认目录路径是否正确，路径不对等于白做。

### 2. BASE_DIR 使用绝对路径

**错误做法：**
```python
BASE_DIR = "/home/tanjing/references/cursor/totoro"  # 硬编码绝对路径
```

**正确做法：**
```python
BASE_DIR = os.path.dirname(os.path.abspath(__file__))  # 脚本所在目录
```

### 3. 没有先读 skill 就开始生成

必须先阅读 skill 中关于光标主题的完整规范，确认以下信息再动手：
- 文件数量（134 个）
- 文件名列表（与 dark-sense 一致）
- 目录结构（cursors/ + index.theme + cursor.theme）
- 命名要求（不与已有主题重复）

---

## 二、成功的关键要素

### 1. 正确的目录结构
```
references/cursor/新主题名/
├── generate.py          # 生成脚本
├── index.theme          # 主题元数据
├── cursor.theme         # 继承配置
├── src/                 # 中间 PNG 文件（生成后清理）
└── cursors/             # 最终 Xcursor 文件（134 个）
```

### 2. 文件数量必须精确为 134

- 113 个命名光标 + 21 个 hex 别名光标 = 134
- 生成完成后必须验证：`ls cursors/ | wc -l` 应等于 134
- 多一个或少一个都说明有问题
- **常见坑**：容易多加 `no-drop`、`clock` 等 dark-sense 中不存在的光标

### 3. xcursorgen hotspot 坐标越界处理

**问题：** xcursorgen 在 hotspot 坐标超过图片尺寸时会静默失败（exit code 1，无错误信息）

**场景：** 24px 图片但 hotspot y=28

**解决方案：** 在调用 xcursorgen 前 clamp 坐标
```python
clamped_hx = min(hx, sz - 1)
clamped_hy = min(hy, sz - 1)
```

### 4. 透明度处理

**错误做法：** 将 RGBA 图片合成为 RGB + 白色背景
```python
rgb = Image.new('RGB', (size, size), (255, 255, 255))
rgb.paste(img, mask=img.split()[3])
return rgb  # ❌ 白色背景
```

**正确做法：** 直接返回 RGBA 图片
```python
return img  # ✅ 保留 alpha 通道
```

xcursorgen 完全支持 RGBA PNG 格式，不需要转换。

### 5. 多尺寸支持

每个光标需要 5 个尺寸：24、32、48、64、96 像素。
动画光标还需要 10 帧 × 5 尺寸 = 50 帧。

### 6. Hex 别名硬链接

21 个 hex 命名的光标是普通命名的硬链接（共享 inode），不是独立文件。

---

## 三、完整工作流程

1. **读 skill** → 确认光标主题规范
2. **确认路径** → `mkdir -p references/cursor/新主题名/cursors`
3. **检查命名** → 确认主题名不与 `/usr/share/icons/` 中已有主题重复
4. **编写生成脚本** → BASE_DIR 使用脚本相对路径，支持 5 种尺寸
5. **生成光标** → PNG → xcursorgen → Xcursor
6. **验证数量** → `ls cursors/ | wc -l` 应等于 134
7. **验证格式** → `file cursors/default` 应显示 "X11 cursor"
8. **安装主题** → `sudo cp -r 新主题名 /usr/share/icons/`
9. **激活主题** → `gsettings set org.ukui.peripherals-mouse cursor-theme "新主题名"`

---

## 四、调试技巧

### 验证 Xcursor 文件
```bash
file cursors/default    # 应显示 "X11 cursor"
ls cursors/ | wc -l     # 应显示 134
```

### 检查透明度
```python
# 直接读取 Xcursor 文件的像素数据验证 alpha 通道
# BGRA 格式，第 4 个字节是 alpha
```

### 定位 xcursorgen 失败
xcursorgen 失败时不输出错误信息，需要逐一测试每个光标来定位：
```bash
xcursorgen config.cfg output && echo OK || echo FAILED
```

---

## 六、光标文件生成的核心技术

### 1. Xcursor 二进制格式

Xcursor 文件由以下部分组成：

**文件头（16 字节）：**
- 魔数：`Xcur`（4 字节）
- 版本号：`0001 0000`（4 字节，小端）
- TOC 条目数：`N`（4 字节，小端）
- 保留：`00000000`（4 字节）

**TOC 条目（每个 12 字节）：**
- 条目类型：1 = 位图图像（4 字节）
- 子类型/尺寸：像素尺寸（4 字节）
- 位置：从文件头到图像数据的偏移量（4 字节）

**图像头（36 字节）：**
- 图像头大小：`36`（4 字节）
- 宽度：像素宽度（4 字节）
- 高度：像素高度（4 字节）
- X 热点：hotspot x 坐标（4 字节）
- Y 热点：hotspot y 坐标（4 字节）
- 延迟：动画帧延迟毫秒（4 字节，静态光标为 0）
- 像素数据偏移：图像头大小 + 像素数据大小（4 字节）
- 保留：20 字节

**像素数据：**
- 格式：BGRA（每像素 4 字节，小端）
- 排列：从上到下，从左到右
- 总大小 = 宽 × 高 × 4 字节

### 2. 从 PNG 到 Xcursor 的生成流程

**步骤 1：生成 PNG 源图片**
```python
from PIL import Image, ImageDraw

# 创建 RGBA 图片（保留透明度）
img = Image.new('RGBA', (size, size), (0, 0, 0, 0))
draw = ImageDraw.Draw(img)

# 绘制光标图形（使用 RGBA 颜色）
# ... 各种绘制操作 ...

# 保存为 PNG（保留 alpha 通道）
img.save(f"{name}_{size}.png")
```

**步骤 2：生成 xcursorgen 配置文件**
```
# 格式：尺寸 hotspot_x hotspot_y 图片路径 [延迟]
32 16 16 default_32.png 0
48 24 24 default_48.png 0
96 48 48 default_96.png 0
```

**步骤 3：调用 xcursorgen 编译**
```bash
xcursorgen default.cfg cursors/default
```

**步骤 4：验证输出**
```bash
file cursors/default  # 应显示 "X11 cursor"
```

### 3. 使用 Python 直接生成 Xcursor（不依赖 xcursorgen）

当 xcursorgen 不可用时，可以直接用 Python 生成二进制 Xcursor 文件：

```python
import struct
from PIL import Image

def create_xcursor(png_path, output_path, size, hx, hy):
    """从单个 PNG 创建 Xcursor 文件"""
    img = Image.open(png_path).convert('RGBA')
    img = img.resize((size, size), Image.LANCZOS)

    # 将 RGBA 转为 BGRA（Xcursor 格式要求）
    pixels = img.load()
    pixel_data = bytearray()
    for y in range(size):
        for x in range(size):
            r, g, b, a = pixels[x, y]
            pixel_data.extend([b, g, r, a])  # BGRA 小端

    # 构建 Xcursor 文件
    image_header_size = 36
    pixel_size = len(pixel_data)
    total_image_size = image_header_size + pixel_size

    # 文件头 (16 字节)
    header = struct.pack('<4sIII', b'Xcur', 0x00010000, 1, 0)

    # TOC 条目 (12 字节)
    toc = struct.pack('<III', 1, size, 16)  # 类型=1, 子类型=尺寸, 偏移=16

    # 图像头 (36 字节)
    image_header = struct.pack('<IIIIIIIII',
        image_header_size,  # 图像头大小
        size,               # 宽度
        size,               # 高度
        hx,                 # 热点 x
        hy,                 # 热点 y
        0,                  # 延迟（静态=0）
        total_image_size,   # 像素数据偏移
        0, 0, 0)            # 保留

    with open(output_path, 'wb') as f:
        f.write(header)
        f.write(toc)
        f.write(image_header)
        f.write(pixel_data)
```

### 4. 多尺寸 Xcursor（一个文件包含多个尺寸）

一个 Xcursor 文件可以包含多个尺寸，系统自动选择最合适的：

```python
def create_multi_size_xcursor(png_paths, output_path, hotspots):
    """创建包含多个尺寸的 Xcursor 文件"""
    images = []
    for png_path in png_paths:
        size = 对应尺寸
        hx, hy = hotspots.get(size, (4, 2))
        img = Image.open(png_path).convert('RGBA')
        # ... 处理像素数据 ...
        images.append((size, hx, hy, pixel_data))

    # 计算偏移量
    header_size = 16
    toc_size = 12 * len(images)
    image_header_size = 36

    offset = header_size + toc_size
    entries = []
    for size, hx, hy, pixel_data in images:
        total = image_header_size + len(pixel_data)
        entries.append((size, hx, hy, pixel_data, offset, total))
        offset += total

    # 写入文件
    # ... 文件头 + TOC + 各图像头和像素数据 ...
```

### 5. 动画光标生成

动画光标在同一个尺寸下包含多个帧，每帧有延迟：

```python
# xcursorgen 配置格式：
# 尺寸 hotspot_x hotspot_y 图片路径 延迟(毫秒)
32 16 16 wait_32_0.png 100
32 16 16 wait_32_1.png 100
32 16 16 wait_32_2.png 100
# ... 10 帧 ...
48 24 24 wait_48_0.png 100
# ...
```

**Totoro 实战：** watch_anim 有 10 帧，每帧延迟 100ms，共 5 个尺寸 = 50 个图像条目。

### 6. 常见光标绘制模式

使用 PIL 绘制不同形状的光标：

| 光标类型 | 基本形状 | 绘制方法 |
|----------|----------|----------|
| 箭头（arrow/pointer） | 三角形 + 尾部 | `draw.polygon()` |
| 十字（crosshair） | 两条交叉线 | `draw.line()` |
| 手型（hand） | 手掌 + 手指 | `draw.polygon()` + `draw.rectangle()` |
| 文本（text/ibeam） | 竖线 + 横线 | `draw.rectangle()` |
| 调整大小（resize） | 双向箭头 | 两个单箭头 + 连接线 |
| 花形（fleur） | 四向箭头 | 四个方向的箭头组合 |
| 旋转/斜角 | 对角箭头 | 45 度方向的箭头 |
| 禁用（not-allowed） | 圆圈 + 斜线 | `draw.ellipse()` + `draw.line()` |

### 7. 配色方案选择

Totoro 配色示例：
```python
COLORS = {
    'gray':      (123, 141, 158, 255),   # 主体颜色 #7B8D9E
    'cream':     (255, 245, 225, 255),   # 高亮颜色 #FFF5E1
    'leaf_green':(143, 188, 143, 255),   # 叶子绿色 #8FBC8F
    'moss':      (107, 143, 113, 255),   # 苔藓绿 #6B8F71
    'soot_black':(58, 58, 58, 255),      # 煤烟黑 #3A3A3A
    'outline':   (58, 74, 90, 255),      # 轮廓线 #3A4A5A
}
```

**设计原则：**
- 使用半透明边缘（alpha < 255）做抗锯齿
- 主体颜色与轮廓线形成对比
- 避免纯白/纯黑，使用柔和色调
- 动画帧之间保持连贯性

### 8. 光标分组与别名

一个光标设计可以对应多个名称（别名），减少编译次数：

```python
# 设计到名称的映射
DESIGN_MAP = {
    # 设计名称: ([别名列表], hotspot_x, hotspot_y)
    'default': (['left_ptr', 'left_arrow', 'arrow', 'top_left_arrow', 'move'], 4, 2),
    'size_hor': (['ew-resize', 'h_double_arrow', 'col-resize', 'sb_h_double_arrow', 'split_h', 'double_arrow'], 16, 8),
    # ...
}
```

**分组编译策略：**
1. 确定设计名称与别名的映射关系
2. 只为设计名称生成 PNG 和编译 Xcursor
3. 将编译结果复制（或硬链接）到所有别名文件
4. Hex 别名使用硬链接（共享 inode）

### 9. xcursorgen 配置文件格式详解

```
# 每行格式：尺寸 hotspot_x hotspot_y 图片路径 [延迟]
# 静态光标不需要延迟，动画光标必须指定延迟（毫秒）

# 示例：default 光标（3 个尺寸）
24 4 2 default_24.png 0
32 4 2 default_32.png 0
48 8 4 default_48.png 0

# 示例：wait 动画光标（3 个尺寸 × 10 帧）
24 16 16 wait_24_0.png 100
24 16 16 wait_24_1.png 100
24 16 16 wait_24_2.png 100
# ... 共 30 行 ...
```

### 10. 生成脚本模板

以下是生成光标主题的最小完整脚本模板：

```python
#!/usr/bin/env python3
"""光标主题生成脚本模板"""
import os, shutil, subprocess, glob
from PIL import Image, ImageDraw

# 路径（相对于脚本所在目录）
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SRC_DIR = os.path.join(BASE_DIR, "src")
OUT_DIR = os.path.join(BASE_DIR, "cursors")
SIZES = [24, 32, 48, 64, 96]

def draw_cursor(name, size):
    """绘制光标 PNG，返回 Image 对象"""
    img = Image.new('RGBA', (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    # ... 根据 name 绘制不同光标 ...
    return img

def compile_cursor(name, png_dir, hotspots):
    """编译多尺寸 Xcursor"""
    lines = []
    for sz in SIZES:
        hx, hy = hotspots.get(name, (4, 2))
        hx, hy = min(hx, sz - 1), min(hy, sz - 1)  # clamp
        png = os.path.join(png_dir, f"{name}_{sz}.png")
        lines.append(f"{sz} {hx} {hy} {png} 0")

    cfg = os.path.join(png_dir, f"{name}.cfg")
    out = os.path.join(OUT_DIR, name)
    with open(cfg, 'w') as f:
        f.write('\n'.join(lines) + '\n')

    result = subprocess.run(['xcursorgen', cfg, out],
                          capture_output=True, text=True)
    return result.returncode == 0

def main():
    # 清理并创建目录
    for d in [SRC_DIR, OUT_DIR]:
        if os.path.exists(d):
            shutil.rmtree(d)
        os.makedirs(d)

    # 1. 生成 PNG
    for name in CURSOR_NAMES:
        for sz in SIZES:
            img = draw_cursor(name, sz)
            img.save(os.path.join(SRC_DIR, f"{name}_{sz}.png"))

    # 2. 编译 Xcursor
    for name in CURSOR_NAMES:
        if compile_cursor(name, SRC_DIR, HOTSPOTS):
            print(f"OK: {name}")
        else:
            print(f"FAIL: {name}")

    # 3. 清理中间文件
    for f in glob.glob(os.path.join(SRC_DIR, "*")):
        os.remove(f)

    print(f"Done: {len(os.listdir(OUT_DIR))} cursors")

if __name__ == "__main__":
    main()
```

---

## 七、常见失败案例记录

| 日期 | 错误 | 原因 | 修复 |
|------|------|------|------|
| 2026-05-21 | 光标生成到 `~/totoro-cursor-theme/` | 没读 skill，自行创建路径 | 移到 skill 目录下 |
| 2026-05-21 | BASE_DIR 使用绝对路径 | 硬编码 `/home/tanjing/...` | 改用 `os.path.dirname(__file__)` |
| 2026-05-21 | 光标有白色背景 | RGBA 转 RGB 时合成白色背景 | 直接返回 RGBA |
| 2026-05-21 | sb_down_arrow 编译失败 | hotspot y=28 超出 24px 图片 | clamp hotspot 坐标 |
| 2026-05-21 | 文件数 135 而非 134 | 多了 no-drop、clock 光标 | 删除多余光标 |
| 2026-05-21 | 安装到 `~/.local/share/icons/` | sudo 无权限后使用错误路径 | 应用 sudo cp 到 `/usr/share/icons/` |
