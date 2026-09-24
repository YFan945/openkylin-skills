---
name: commit-classifier
description: Automatically classify commit types (feature/bugfix/other and their subtypes) based on the commit message and assess priority (high/medium/low). Use when the user needs to analyze commits, classify commit records, evaluate patch importance, count code contribution types, or determine commit priority. Supports single-commit analysis and batch commit analysis.
---

# Commit Classification and Priority Assessment

Automatically determine the type and priority of a commit from its commit message. Suitable for open source community contribution statistics, code review, and release analysis scenarios.

## Core Capabilities

1. **Type classification**: classify commits into three major categories (feature / bugfix / other) and their subtypes
2. **Priority assessment**: determine importance (high / medium / low) based on commit type, content, and amount of code changes
3. **Batch processing**: supports single-commit analysis and Excel/CSV batch analysis

## Type Classification Rules

### Major Categories
| Category | Description |
|------|------|
| feature | New features, new capabilities, added support |
| bugfix | Defect fixes, issue corrections, security vulnerability fixes |
| other | Maintenance commits, documentation updates, formatting changes, etc. |

### Subtypes (20+ Seed Types)
| Subtype | Parent category | Typical markers |
|------|----------|----------|
| feature | feature | feat:, 新增, 添加, 支持, implement |
| bugfix | bugfix | fix:, 修复, 解决, bug, crash, CVE |
| merge | other | Merge branch, merge upstream |
| sync | other | import upstream, sync from |
| packaging | other | debian/, packaging:, dcontrol |
| refactor | other | refactor:, 重构 |
| remove | other | remove, 删除, 移除 |
| changelog | other | changelog:, 更新日志 |
| translation | other | weblate, translated using |
| docs | other | docs:, README, 文档 |
| version_bump | other | update version, bump |
| chore | other | chore:, 杂务 |
| style | other | style:, 格式调整 |
| rebuild | other | rebuild, no-change rebuild |
| init | other | initial commit, init |
| generic_update | other | update, 更新 (cannot be classified into any subtype above) |
| other | other | Cannot be clearly classified |

## Priority Assessment Rules

| Priority | Assessment rules |
|--------|----------|
| **High** | bugfix or feature type; or involves keywords such as security/CVE/vulnerability/data loss/deadlock; or code changes exceed 2000 lines |
| **Medium** | sync / packaging / refactor / remove types; or chore type with more than 200 changed lines |
| **Low** | merge / changelog / translation / docs / version_bump / style / rebuild / init / generic_update and anything else that cannot be clearly determined |

## Usage

### Single Commit Analysis
The user provides a commit message; return the type and priority.

Input example:
```
分析这个 commit：
fix(ui): 修复按钮点击后无响应的问题
```

Output example:
```
类型：bugfix
优先级：高
分析：以 fix( 开头，属于缺陷修复，bugfix 类型默认高优先级。
```

### Batch Analysis
The user provides an Excel/CSV file path containing a list of commits; return a classification result file.

Input example:
```
分析这个文件里的所有 commit：/path/to/commits.xlsx
```

Expected file format:
- Must contain a commit message column (patch description/description/message)
- Optionally contains code change line counts (added lines, deleted lines)

Output: generate an Excel file with classification results.

## Workflow

1. Determine the input type: a single commit or a batch file
2. If a single commit: call classify_commit() directly, analyze, and return the result
3. If a batch file:
   - Read the file (.xlsx / .csv supported)
   - Identify the commit message column and the optional line-count column
   - Classify each entry and assess its priority
   - Write the result file and return a statistics summary
4. Return classification statistics (type distribution, priority distribution, cross statistics)

## Notes

- Classification order: first check for special types such as merge/translation/sync, then bugfix, and finally feature
- Both Chinese and English commit messages must be supported
- The first line of a commit message is usually the most important; analyze it first
- If the commit message is empty or cannot be classified, classify it as other/other with low priority
