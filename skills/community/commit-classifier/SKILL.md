---
name: commit-classifier
description: 根据commit message自动分类commit类型（feature/bugfix/other及其细类）并评估优先级（高/中/低）。当用户需要分析commit、分类提交记录、评估补丁重要性、统计代码贡献类型、判断commit优先级时使用。支持单条commit分析和批量commit分析。
---

# Commit 分类与优先级评估

根据 commit message 自动判断 commit 的类型和优先级，适用于开源社区贡献统计、代码审查、版本发布分析等场景。

## 核心能力

1. **类型分类**：将 commit 分为三大类（feature / bugfix / other）及细类
2. **优先级评估**：根据 commit 类型、内容、代码变更量判断重要性（高 / 中 / 低）
3. **批量处理**：支持单条 commit 分析和 Excel/CSV 批量分析

## 类型分类规则

### 三大类
| 大类 | 说明 |
|------|------|
| feature | 新功能、新特性、新增支持 |
| bugfix | 缺陷修复、问题修正、安全漏洞修复 |
| other | 维护性提交、文档更新、格式调整等 |

### 细类（20+ 种子类型）
| 细类 | 归属大类 | 典型特征 |
|------|----------|----------|
| feature | feature | feat:、新增、添加、支持、implement |
| bugfix | bugfix | fix:、修复、解决、bug、crash、CVE |
| merge | other | Merge branch、merge upstream |
| sync | other | import upstream、sync from |
| packaging | other | debian/、packaging:、dcontrol |
| refactor | other | refactor:、重构 |
| remove | other | remove、删除、移除 |
| changelog | other | changelog:、更新日志 |
| translation | other | weblate、translated using |
| docs | other | docs:、README、文档 |
| version_bump | other | update version、bump |
| chore | other | chore:、杂务 |
| style | other | style:、格式调整 |
| rebuild | other | rebuild、no-change rebuild |
| init | other | initial commit、init |
| generic_update | other | update、更新（无法归入以上细类） |
| other | other | 无法明确分类 |

## 优先级评估规则

| 优先级 | 判定规则 |
|--------|----------|
| **高** | bugfix 或 feature 类型；或涉及安全/CVE/漏洞/数据丢失/死锁等关键词；或代码变更量 > 2000 行 |
| **中** | sync / packaging / refactor / remove 类型；或 chore 类型但变更量 > 200 行 |
| **低** | merge / changelog / translation / docs / version_bump / style / rebuild / init / generic_update 及其他无法明确判定的 |

## 使用方式

### 单条 Commit 分析
用户提供 commit message，返回类型和优先级。

输入示例：
```
分析这个 commit：
fix(ui): 修复按钮点击后无响应的问题
```

输出示例：
```
类型：bugfix
优先级：高
分析：以 fix( 开头，属于缺陷修复，bugfix 类型默认高优先级。
```

### 批量分析
用户提供 Excel/CSV 文件路径，包含 commit 列表，返回分类结果文件。

输入示例：
```
分析这个文件里的所有 commit：/path/to/commits.xlsx
```

期望文件格式：
- 必须包含 commit message 列（补丁说明/描述/message）
- 可选包含代码变更行数（新增行数、删除行数）

输出：生成带分类结果的 Excel 文件。

## 工作流程

1. 判断用户输入类型：单条 commit 或批量文件
2. 如果是单条：直接调用 classify_commit() 分析并返回结果
3. 如果是批量文件：
   - 读取文件（支持 .xlsx / .csv）
   - 识别 commit message 列和可选的行数列
   - 逐条分类并评估优先级
   - 输出结果文件并返回统计摘要
4. 返回分类统计结果（类型分布、优先级分布、交叉统计）

## 注意事项

- 分类优先级：先检查是否 merge/translation/sync 等特殊类型，再检查 bugfix，最后检查 feature
- 中文和英文 commit message 都需要支持
- commit message 通常第一行最关键，优先分析第一行
- 如果 commit message 为空或无法分类，归为 other/other，优先级为低
