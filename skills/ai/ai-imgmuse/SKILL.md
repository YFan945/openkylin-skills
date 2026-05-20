# 图片姬（ImgMuse）- AI 绘图 Prompt 生成器

## 技能描述

输入主题描述，AI 自主分析主体特征、决定艺术风格、推荐配色构图，输出结构化 AI 绘图 Prompt。支持 14 维度全面分析，输出 Markdown/JSON/纯文本/英文四种格式，适用于 Midjourney、Stable Diffusion、DALL-E 等主流绘图工具。

## 使用场景

- 想用 AI 画图但不知道怎么写 Prompt
- 需要结构化的高质量绘图提示词
- 角色/场景/产品的插画 Prompt 生成
- 社交媒体配图创作
- 系列插图保持风格一致性

## 执行流程

### 1. 理解需求

确认生成主题、用途、特殊要求（风格偏好、画面比例、是否需要文字）。

### 2. 分析主体

AI 自主完成：搜索/分析主体背景、提取标志性特征、确定世界观调性。

### 3. 决定风格

AI 根据主题特性推荐最合适风格。用户有明确偏好则优先遵循。

### 4. 填充 14 维度

| 层级 | 维度 | 说明 |
|------|------|------|
| **主体层** | subject / age / model / face / pose / hair | 主体是什么、年龄、体型、面容、姿态、发型 |
| **服装层** | costume | 服装材质、颜色、风格 |
| **风格层** | style / mood | 艺术风格、情绪氛围 |
| **环境层** | environment / lighting / composition | 场景、光影、构图 |
| **控制层** | negative / aspect_ratio | 避免元素、画面比例 |

每个维度先写基础描述，再列特征列表（3-5 关键词），补充细节。

### 5. 输出

输出四种格式：

| 格式 | 用途 |
|------|------|
| Markdown 结构化版 | 含完整维度描述，便于理解 |
| JSON 版 | 便于程序调用/二次编辑 |
| 纯文本版 | 直接复制到绘图工具 |
| 英文版 | 适用于 Midjourney/Stable Diffusion |

## 风格参考表

| 风格 | 关键词 | 适用 |
|------|--------|------|
| 新海诚动漫风 | Makoto Shinkai anime, detailed background | 情感叙事 |
| 赛博朋克 | cyberpunk, neon lights, rain | 科幻、都市暗面 |
| 水墨风 | ink wash painting, brush stroke | 古风、武侠 |
| 浮世绘 | ukiyo-e, woodblock print | 和风、传统 |
| 厚涂 | impasto, oil painting texture | 史诗、幻想 |
| 极简 | minimalist, clean lines | 现代、概念 |
| 3D 渲染 | 3D render, Octane render | 产品展示、写实 |

## 画面比例说明

| 比例 | 用途 |
|------|------|
| 2:3 | 竖版海报、角色立绘 |
| 16:9 | 宽幅场景、桌面壁纸 |
| 9:16 | 手机壁纸、短视频封面 |
| 1:1 | 社交媒体头像 |
| 4:3 | 叙事插图 |
| 21:9 | 电影级宽屏 |

## 依赖技能

- 无特殊依赖

## 输出产物

1. **Markdown 结构化 Prompt**：含完整维度描述
2. **JSON 格式 Prompt**：便于程序调用
3. **纯文本 Prompt**：可复制直接使用
4. **英文 Prompt**：适用于 Midjourney/Stable Diffusion

## 注意事项

1. 文字内容与样式参数严格分离
2. 同一系列插画锁定同一套风格关键词
3. 如需文字，确认用户内容后再生成
4. 无人物时跳过 age/face/pose/hair 维度
