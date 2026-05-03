# openKylin 公众号封面生成技能

## 技能描述
为 openKylin 微信公众号文章生成符合品牌规范的封面图片，支持安全公告、版本发布、活动宣传等多种主题。

## 使用场景
- 需要为 openKylin 微信公众号文章生成封面图片
- 安全漏洞公告封面（红色警示风格）
- 版本发布封面（蓝色科技风格）
- 活动宣传封面（活力撞色风格）
- 社区新闻封面

## 封面设计规范

### 基本规格
| 参数 | 规范 |
|------|------|
| 尺寸 | 1200 × 523 像素（21:9 比例） |
| 格式 | JPG（质量 ≥ 95） |
| 文件大小 | ≤ 500KB（建议） |

### 品牌规范
| 元素 | 规范 |
|------|------|
| Logo | openKylin 官方 logo（openkylin_logo1_01.png） |
| Logo 位置 | 左上角，padding 22px |
| Logo 高度 | 36px（等比缩放） |
| Logo 来源 | https://www.openkylin.top/public/images/openkylin/openkylin_logo1_01.png |

### 风格规范
- **整体风格**：极简科技风，低饱和度浅灰白底，哑光肌理感
- **背景色调**：RGB(222, 226, 230) 为参考基色
- **中心视觉**：3D 等轴测视角的科技元素（根据主题选择）
- **配色原则**：冷灰+蓝为主调，橙红为警示色，整体克制专业

### 文案规范
| 元素 | 规范 |
|------|------|
| 位置 | 底部白色横幅，居中 |
| 字体 | NotoSansCJK-Bold |
| 字号 | 36-38px |
| 安全类文案颜色 | 红色 RGB(210, 40, 30) |
| 常规类文案颜色 | 蓝色 RGB(0, 82, 155) |
| 文字下方间距 | ≥ 35px |
| 横幅上方间距 | ≥ 14px |

### 主题视觉元素参考
| 主题类型 | 中心视觉元素 | 主色调 |
|----------|-------------|--------|
| 安全公告 | 带裂痕的盾牌挂锁 + 警示灯 | 冷灰 + 红色警示 |
| 版本发布 | 芯片/电路/升级箭头 | 冷灰 + 蓝色 |
| 活动宣传 | 键帽/像素元素/装饰 | 冷灰 + 活力撞色 |
| 社区新闻 | 开源符号/协作元素 | 冷灰 + 蓝/绿 |

## 执行流程

### 1. 确定主题和文案
与用户确认封面主题类型和底部文案内容。

### 2. 生成底图
使用 AI 生图工具生成 1200×523 比例的底图：
- **关键要求**：底图中不要包含任何文字和 logo
- 提示词需包含主题对应的视觉元素
- 风格描述要包含"极简科技风、浅灰白底、哑光肌理"

### 3. 裁剪到精确尺寸
AI 生成的图片通常不是精确的 1200×523，需要用 PIL 裁剪：
```python
from PIL import Image
img = Image.open('底图.jpg')
w, h = img.size
target_ratio = 1200/523
current_ratio = w/h
if current_ratio > target_ratio:
    new_w = int(h * target_ratio)
    left = (w - new_w) // 2
    img = img.crop((left, 0, left + new_w, h))
else:
    new_h = int(w / target_ratio)
    top = (h - new_h) // 2
    img = img.crop((0, top, w, top + new_h))
img = img.resize((1200, 523), Image.LANCZOS)
```

### 4. 合成 Logo 和文案
用 PIL 进行合成，按以下顺序操作：

#### 4a. 覆盖 Logo 区域杂点
AI 生成的底图可能在左上角产生尺寸标注等杂字，需用背景色覆盖：
```python
draw = ImageDraw.Draw(img)
bg_color = (222, 226, 230)
draw.rectangle([0, 0, 370, 80], fill=bg_color)
```

#### 4b. 粘贴 Logo
```python
logo = Image.open('openkylin_logo.png').convert('RGBA')
logo_w, logo_h = logo.size
scale = 36 / logo_h
new_logo_w = int(logo_w * scale)
logo_resized = logo.resize((new_logo_w, 36), Image.LANCZOS)
img.paste(logo_resized, (22, 22), logo_resized)
```

#### 4c. 扫描清除 Logo 区域杂点
Logo 下方可能出现小黑点，需扫描清除：
```python
for x in range(0, 370):
    for y in range(0, 80):
        r, g, b = img.getpixel((x, y))[:3]
        if 22 <= x <= 22 + new_logo_w and 22 <= y <= 22 + 36:
            continue  # 跳过 logo 区域
        if r < 80 and g < 80 and b < 80:
            img.putpixel((x, y), bg_color)
```

#### 4d. 添加底部文案
```python
font = ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc', 38)
text = "用户指定的文案"
bbox = draw.textbbox((0, 0), text, font=font)
text_w = bbox[2] - bbox[0]
text_h = bbox[3] - bbox[1]
text_x = (1200 - text_w) // 2
text_y = 523 - text_h - 35

# 白色横幅
draw.rectangle([0, text_y - 14, 1200, 523], fill=(255, 255, 255, 220))
# 文字阴影
draw.text((text_x + 2, text_y + 2), text, fill=(0, 0, 0, 60), font=font)
# 主文字
color = (210, 40, 30)  # 红色（安全类）或 (0, 82, 155)（蓝色，常规类）
draw.text((text_x, text_y), text, fill=color, font=font)
```

### 5. 保存输出
```python
img.save('封面.jpg', quality=95)
```

## 配置参数

| 参数 | 默认值 | 说明 |
|------|--------|------|
| 封面宽度 | 1200 | 像素 |
| 封面高度 | 523 | 像素 |
| Logo padding | 22 | 像素 |
| Logo 高度 | 36 | 像素 |
| 文案字号 | 38 | px |
| 安全类文案颜色 | (210, 40, 30) | 红色 |
| 常规类文案颜色 | (0, 82, 155) | 蓝色 |
| 背景参考色 | (222, 226, 230) | 浅灰 |
| 杂点检测阈值 | 80 | RGB 各通道低于此值视为杂点 |

详细配置见 [config.json](config.json)

## 依赖技能
- `image_generate`：AI 生图工具，生成底图

## 输出产物
1. **封面图片**：1200×523 像素的 JPG 文件

## 注意事项
1. AI 生成的底图必须在提示词中明确要求"不要包含任何文字和logo"
2. 左上角区域是 logo 专用区，任何 AI 生成的标注/杂字都要覆盖
3. Logo 下方可能有小黑点，必须扫描清除
4. 底部文案区域需留足空间，确保文字完整显示不被截断
5. 不要在封面中使用"国产"相关表述
6. 封面整体氛围要专业克制，安全类可适当紧迫感但不要恐吓

## 常见问题

### Q: AI 生成的图片左上角有尺寸标注怎么办？
A: 用背景色覆盖整个 logo 区域（0,0 到 370,80），然后重新粘贴 logo。这是 AI 生图的常见问题。

### Q: Logo 下方出现小黑点？
A: 扫描 logo 区域附近所有像素，RGB 值均低于 80 的像素替换为背景色。这是 PNG 合成时的边缘渲染问题。

### Q: 底部文案显示不全？
A: 确保文字 y 坐标计算时留出足够底部间距（至少 35px），同时白色横幅要从文字上方 14px 处开始。

### Q: 如何选择文案颜色？
A: 安全类/警示类用红色 RGB(210,40,30)，常规类/发布类用蓝色 RGB(0,82,155)。
