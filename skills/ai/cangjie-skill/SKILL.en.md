# Cangjie Skill (仓颉 Skill, cangjie-skill) — Distill Books/Videos/Podcasts into Executable AI Skills

## Skill Description

Distills the methodologies found in high-value content — books, long videos, podcasts, courses, interviews — into a set of atomic, real-world-invocable Skills for AI Agents. Core idea: it is not about summarizing, but about structured reuse — let the AI Agent invoke knowledge for you, instead of letting content gather dust in your bookmarks.

- **Upstream project**: https://github.com/kangarooking/cangjie-skill
- **Official website**: https://cangjie-skill.pages.dev/
- **License**: MIT
- **Stars**: 5.3K+ (2026-07)

## Applicable Scenarios

- The user says "break down Poor Charlie's Almanack for me" / "distill the Selected Works of Mao into skills"
- Extract the methodology of a long Bilibili video/podcast/course into a reusable Skill
- Turn any long-form, systematically expressed content into an Agent-invocable toolkit
- The user says "distill a book" / "turn a book into skills"

## Core Methodology: RIA-TV++

A seven-stage pipeline that turns raw text into a structured Skill toolkit:

| Stage | Name | Output |
|------|------|------|
| 0 | Adler whole-book understanding | BOOK_OVERVIEW.md |
| 1 | 5 extractors run in parallel (frameworks/principles/cases/counterexamples/terms) | Pool of candidate methodology units |
| 1.5 | Triple validation filter (cross-domain corroboration + predictive power + uniqueness) | verified.md (pass rate typically 25-50%) |
| 2 | RIA++ construction (six-dimension structure: R/I/A1/A2/E/B) | SKILL.md for each Skill |
| 3 | Zettelkasten linking | INDEX.md + GLOSSARY.md |
| 4 | Stress testing (including cross-Skill confusion tests) | test-prompts.json |
| 5 | Delivery | DIGEST.md long-form digest + install into the skills directory |

## Input Requirements

Confirm the following with the user before execution:
1. **Text source**: path to a PDF / EPUB / TXT / subtitle file / transcript. Do not distill "from memory" without the text
2. **Content metadata**: book title + author + publication year; or video/podcast title + author + publish date
3. **First pilot run or not**: for first-time use, it is recommended to distill 1 piece of content first to validate the pipeline

## Output Structure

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

## Quality Red Lines

1. Every Skill must pass all three validations (cross-domain corroboration / predictive power / uniqueness)
2. Every Skill must have the complete six sections R / I / A1 / A2 / E / B
3. Original quotes ≤150 characters per passage (≤100 words per passage in English)
4. Every Skill must have a test-prompts.json, including decoy tests (scenarios where it should NOT be invoked)
5. The description field must clearly state the trigger conditions

## Ecosystem Positioning

| Project | Positioning |
|------|------|
| [nuwa-skill](https://github.com/alchaincyf/nuwa-skill) | Distills people (mindsets / expression DNA) |
| **cangjie-skill** (this skill) | Distills books (methodologies / frameworks / principles) |
| [darwin-skill](https://github.com/alchaincyf/darwin-skill) | Evolves any Skill |

## Examples of Distilled Skill Packs

| Source | Number of Skills |
|------|----------|
| Buffett's shareholder letters (1957-2023) | 20 |
| Selected Works of Mao Zedong, Volumes 1-5 | 25 |
| Huangdi Neijing (Suwen + Lingshu) | 22 |
| Andrew Ng's "AI for Everyone" video course | 25 |
| Poor Charlie's Almanack | 12 |
| Cognitive Dividend (认知红利) | 15 |
| The Art of War | 8 |

More details: https://github.com/kangarooking/cangjie-skill

## How to Use

1. The user provides the text content of the book/video/podcast
2. Execute the RIA-TV++ pipeline stage by stage, reporting progress and confirming between stages
3. Finally deliver the structured Skill toolkit plus the long-form digest

## Reference Links

- Repository: https://github.com/kangarooking/cangjie-skill
- Website: https://cangjie-skill.pages.dev/
- Methodology docs: the methodology/ directory in the repository
- Extractor definitions: the extractors/ directory in the repository
- Template files: the templates/ directory in the repository
