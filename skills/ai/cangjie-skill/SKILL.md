# 仓颉 Skill（cangjie-skill）— 把书/视频/播客蒸馏成可执行的 AI Skills

## 技能描述

将书籍、长视频、播客、课程、访谈等高价值内容中的方法论，蒸馏成一组原子化、可被 AI Agent 在真实场景中调用的 Skills 工具包。核心理念：不是做摘要，而是结构化复用——让 AI Agent 帮你调用知识，而不是让内容躺在收藏夹里落灰。

- **上游项目**：https://github.com/kangarooking/cangjie-skill
- **官方网站**：https://cangjie-skill.pages.dev/
- **开源协议**：MIT
- **Star 数**：5.3K+（2026-07）

## 适用场景

- 用户说"帮我拆《穷查理宝典》"/"把毛选蒸馏成 skill"
- 把一个 B 站长视频/播客/课程的方法论提取成可复用 Skill
- 将任何系统性表达的长内容转化为 Agent 可调用的工具包
- 用户说"蒸馏一本书"/"turn a book into skills"

## 核心方法论：RIA-TV++

七阶段流水线，将原始文本变成结构化 Skill 工具包：

| 阶段 | 名称 | 产出 |
|------|------|------|
| 0 | Adler 整书理解 | BOOK_OVERVIEW.md |
| 1 | 5 个提取器并行提取（框架/原则/案例/反例/术语） | 候选方法论单元池 |
| 1.5 | 三重验证筛选（跨域佐证 + 预测力 + 独特性） | verified.md（通过率通常 25-50%） |
| 2 | RIA++ 构造（R/I/A1/A2/E/B 六维结构化） | 每个 Skill 的 SKILL.md |
| 3 | Zettelkasten 链接 | INDEX.md + GLOSSARY.md |
| 4 | 压力测试（含跨 Skill 混淆测试） | test-prompts.json |
| 5 | 交付 | DIGEST.md 精华长文 + 安装到 skills 目录 |

## 输入要求

执行前必须从用户处确认：
1. **内容文本来源**：PDF / EPUB / TXT / 字幕文件 / 转写稿路径。不要在没有文本的情况下"凭记忆"蒸馏
2. **内容元信息**：书名 + 作者 + 出版年；或视频/播客标题 + 作者 + 发布时间
3. **是否首次试点**：首次使用建议先蒸馏 1 份内容验证流程

## 输出结构

```
books/<book-slug>/
├── BOOK_OVERVIEW.md      # 阶段 0：主旨/骨架/术语/批判
├── INDEX.md              # Skill 总览 + 引用图
├── GLOSSARY.md           # 共享术语词典
├── DIGEST.md             # 精华长文
├── verified.md           # 通过三重验证的单元
├── candidates/           # 原始候选池（审计用）
├── rejected/             # 淘汰的单元 + 原因
└── <skill-slug-N>/
    ├── SKILL.md
    ├── test-prompts.json
    └── test-results.md
```

## 质量红线

1. 每个 Skill 必须通过全部三重验证（跨域佐证 / 预测力 / 独特性）
2. 每个 Skill 必须有完整的 R / I / A1 / A2 / E / B 六段
3. 原文引用 ≤150 字/段（英文 ≤100 词/段）
4. 每个 Skill 必须有 test-prompts.json，含诱饵测试（不应调用的场景）
5. description 字段必须明确 trigger 条件

## 生态定位

| 项目 | 定位 |
|------|------|
| [nuwa-skill](https://github.com/alchaincyf/nuwa-skill) | 蒸馏人（思维方式 / 表达 DNA） |
| **cangjie-skill**（本技能） | 蒸馏书（方法论 / 框架 / 原则） |
| [darwin-skill](https://github.com/alchaincyf/darwin-skill) | 进化任意 Skill |

## 已蒸馏的 Skill Packs 示例

| 来源 | Skills 数 |
|------|----------|
| 巴菲特致股东的信（1957-2023） | 20 |
| 《毛泽东选集》第 1-5 卷 | 25 |
| 《黄帝内经》素问+灵枢 | 22 |
| 吴恩达《AI for Everyone》视频课程 | 25 |
| 《穷查理宝典》 | 12 |
| 《认知红利》 | 15 |
| 《孙子兵法》 | 8 |

更多详见 https://github.com/kangarooking/cangjie-skill

## 使用方式

1. 用户提供书籍/视频/播客的文本内容
2. 按 RIA-TV++ 流水线逐步执行，阶段间汇报进度并确认
3. 最终交付结构化 Skill 工具包 + 精华长文

## 参考链接

- 仓库：https://github.com/kangarooking/cangjie-skill
- 官网：https://cangjie-skill.pages.dev/
- 方法论文档：仓库内 methodology/ 目录
- 提取器定义：仓库内 extractors/ 目录
- 模板文件：仓库内 templates/ 目录
