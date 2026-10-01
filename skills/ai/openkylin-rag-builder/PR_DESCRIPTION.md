# [Hack-Astron x openKylin #1] openkylin-rag-builder | 双人格本地RAG构建助手（原生768维向量+BM25混合召回）

## 基本信息

| 项 | 值 |
|---|---|
| 技能名称 | `openkylin-rag-builder` |
| 分类 | `skills/ai/` |
| openKylin 版本 | 3.0 (huanghe)，x86_64（ARM64 兼容；RISC-V/LoongArch 自动降级） |
| Astron Agent | 本地开源版，Docker Compose 全栈 13 容器（core-agent/core-workflow/core-rpa/console 等） |
| SkillHub | 本地开源版，Docker Compose 5 容器（server/web/postgres/redis/skill-scanner），技能已发布 global namespace |
| SkillHub 版本 | `20260930.102529`，PUBLISHED，19 文件，139KB |

## 一句话介绍

用户说一句话「**我有什么数据、用来干什么**」，技能自动在 openKylin 上端到端完成：
**采集 → 分块 → 原生768维向量化 → sqlite建库 → BM25+向量双路RRF召回 → 带引用问答 → Markdown报告**。

它会**自动判断你是普通用户还是高级工程师**，给你匹配深浅不同的引导——小白给全程讲解，专家直接给参数注入和技术诊断。

## 技术亮点

### 1. 双人格自适应（渐进式披露）
- 输入含 ≥2 个技术词（chunk/embedding/RRF/HNSW/Rerank/幻觉/知识图谱等 40+ 词表）→ 判定高级用户，解析注入 `chunk_size/overlap/top_k/bm25_weight/vector_weight`，合法性校验后跳过基础讲解
- 否则 → 普通用户，走默认预设，逐步讲解「为什么这么设」

### 2. 三级引擎降级链（任何机器都能跑）
| 优先级 | 向量化 | 说明 |
|--------|--------|------|
| 首选 | openKylin AI SDK 端侧 | `libkylin-coreai-embedding`，768维 gte-base，已真机验证 L2 norm=1.0 |
| 备选 | 本地 ONNX | BGE-small-zh-v1.5，512维，无 AI 子系统时启用 |
| 兜底 | 字符 n-gram hash | 256维，零依赖，任何 openKylin 开箱即跑 |

### 3. 混合检索 + RRF 融合
BM25 精确召回 + 向量语义召回，RRF（Reciprocal Rank Fusion）合并——生产级方案，不依赖固定权重。

### 4. 零第三方 Python 依赖
全部 stdlib（sqlite3/json/re/urllib），openKylin 装完就能跑，不污染系统环境。

### 5. 知识图谱可选路径
默认走向量+BM25；多跳推理问题（"谁的""和什么关系"）可切换三元组图遍历，配置开关在 config.json。

## 执行流程

```
输入「数据 + 用途」一句话
  ↓
intake     双人格判定 → project_spec
collect    采集文档
chunk      标题-正文分块（overlap 10-20%）
embed      原生768维 / 自动降级
store      sqlite3 本地持久化
retrieve   BM25 + 向量双路 RRF
answer     生成式 / 抽取式兜底，附引用
report     Markdown 报告
  ↓
RPA入口   rag_rpa_entry.py :: main(data, query) → dict
```

## 内置知识样本（5份，可直接体验）

| 文件 | 覆盖 |
|------|------|
| rag-basics.md | RAG定义、七步链路、vs微调 |
| rag-retrieval.md | 向量原理、HNSW/IVF/PQ、RRF、Rerank、Chunk、Embedding选型 |
| rag-advanced.md | 幻觉六策略、优化四招、Agentic RAG、工程落地 |
| rag-hallucination.md | 幻觉类型、处理组合、RAGAS评估 |
| openkylin-system.md | 系统操作、AI子系统、Docker、UKUI |

录屏演示：问"RAG是什么"→普通回答；问"混合检索为什么用RRF不固定权重"→技术回答。

## 真机验证

- openKylin 3.0 x86_64，UKUI/Wayland
- AI runtime socket `/tmp/.kylin-ai-runtime-unix/1000/core-textembedding.sock` 连通
- 模型 `ensemble-embd_gte-base_uint8-text` 加载成功，dim=768
- RPA 入口返回 `{"ok": true, "engine": "openkylin-aisdk", "docs": 5, "chunks": 28}`
- 28 个 stdlib unittest 全部通过（TDD 逮住并修复 3 个真 bug）

## 依赖与安全

- **无强制云端依赖**；原生模型未就绪自动降级轻量引擎
- 无敏感信息入库；config.json 中 Gateway API Key 留空
- 许可证：MulanPSL-2.0

## 演示

- `preview.png`：RAG 管线架构图
- `demo.mp4`：SkillHub 控制台 + 终端 RPA 调用 + 报告输出
