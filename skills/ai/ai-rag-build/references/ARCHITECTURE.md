# ai-rag-build 技术架构

## 1. 设计目标

- **端到端可复现**：在 openKylin 上零系统依赖即可跑通（路线②轻量引擎），拿到 AI SDK 装包许可后可一键切原生端侧（路线①）。
- **双人格自适应**：一句话输入，按用户水平（普通/高级）分流引导与配置。
- **RPA + Agent 优势**：不只跑脚本，而是 Agent 编排 + Astron RPA 驱动桌面 UI（导入→建索引→测试问答→截图取证）。

## 2. 模块划分（scripts/）

| 模块 | 职责 | 关键点 |
|---|---|---|
| `intake.py` | 双人格判定 + 参数解析/校验，产出 `project_spec` + `guidance_depth` | 技术词打分（≥2→advanced）；普通→presets、高级→注入参数 |
| `collect.py` | 采集文本类文档（目录/文件递归）；预留 OCR 摄入骨架 | 支持 .md/.txt/.py/.conf 等；OCR 默认关 |
| `chunk.py` | 按「标题-正文」结构分块 + 大小/重叠上限；无标题退化滑动切分 | 避免跨主题碎片 |
| `textutil.py` | 零依赖中文/混合分词（CJK 1/2-gram + 拉丁 token） | BM25 与 hashing 向量共用 |
| `embed.py` | 可插拔向量化引擎 | `AISDKEmbedder`（原生端侧）/ `LightweightEmbedder`（256维 hashing）；`build_embedder` 按可用性选引擎 |
| `store.py` | sqlite3 本地向量库（文本+向量BLOB+元数据） | 零依赖；大数据量可换 FAISS/Chroma |
| `retrieve.py` | BM25 + 向量余弦双路召回融合 | 默认 RRF 排名融合（k=60，纯排名、无权重）；可切换 weighted（归一化加权） |
| `answer.py` | 生成式回答（AI SDK 文本生成）/ 抽取式回答（命中分块抽句+来源） | 无模型也能给出可溯源答案 |
| `report.py` | Markdown 报告（画像/引擎/统计/命中/回答/来源/质量建议） | 作为演示证据 |
| `main.py` | 编排入口（full / intake 两模式） | `--no-native` 强制轻量 |
| `rpa_rag.py` | Astron RPA 驱动脚本 | RPA 模式（UI 自动化）+ demo 模式（headless 跑通+grim 取证） |

## 3. 引擎可插拔设计

```
                    ┌────────────────────────────┐
                    │      embed.py / answer.py   │
                    │   build_embedder/answerer   │
                    └─────────────┬──────────────┘
          preferred(路线①)        │            fallback(路线②)
    ┌───────────────┴─────────┐   │   ┌─────────────────────────┐
    │ openKylin AI SDK        │   │   │  lightweight / extractive │
    │ libkylin-coreai-embedding-dev │   │  零系统依赖              │
    │ libkysdk-genai-nlp-dev   │   │   │  char-ngram hashing      │
    │ 端侧模型(x86/arm)        │   │   │  BM25 + 抽取式回答        │
    └─────────────────────────┘   │   └─────────────────────────┘
                    可用性探测(ctypes) → 不可用自动降级
```

- 路线①：`AISDKEmbedder` 通过 ctypes 加载 SDK 库，探测 `text_embedding_create/init` 成功即视为可用；向量取数按 SDK 结构体实现。
- 路线②：无任何系统依赖，openKylin 未装 SDK / 非 x86/arm 架构 / 禁装系统包时自动降级，保证端到端可跑。
- 两引擎共用同一 `store.py` 与 `retrieve.py`，切换只影响向量生成方式。

## 4. RPA 层

`rpa_rag.py` 提供两种模式：
- **RPA 模式**：在装有 Astron Agent RPA 引擎 + openKylin 桌面的环境，用 RPA 原语驱动 UI（打开文件管理器→导入文档→点建索引→输入测试问题→截图取证）。体现「Agent 真在操作桌面」。
- **demo 模式**：共享机/只读环境下 headless 跑通管线，用 `grim` 对报告截图作为端到端证据。

## 5. 路线图

- [x] 0.1.0：双人格 intake + 完整管线 + 轻量降级引擎 + RPA 脚本 + 报告
- [x] 0.2.0：接入 openKylin AI SDK 原生端侧向量化/文本生成（真机验证过 embedding 768维）
- [ ] 0.3.0：OCR 摄入图片/扫描件（`libkysdk-coreai-vision-dev`）
- [x] 0.4.0：知识图谱抽取（软件包依赖/文档实体-关系），多跳遍历进报告
- [x] 0.5.0：SkillHub 发布与版本管理说明
- [ ] 0.6.0：AI SDK 文本生成取数（`AISDKGenerator.answer` 落地后置 available）

## 6. 合规与安全

- 许可 MulanPSL-2.0；不含敏感信息。
- 数据源脱敏后入库；OCR 摄入需用户显式开启。
- 共享/生产机遵循只读交接约束（仅写隔离目录，不装系统包）。