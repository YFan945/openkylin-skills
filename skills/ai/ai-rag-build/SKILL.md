---
name: ai-rag-build
description: 一句话「用什么数据、用在什么方面」即可在 openKylin 上端到端构建本地 RAG 知识库：采集→智能分块→原生 AI SDK 768维向量化→sqlite建库→BM25+向量双路召回→RRF融合→带引用来源的问答→Markdown报告。自动按用户水平（普通/高级）分级引导，支持混合检索、Rerank、幻觉处理、知识图谱多跳。原生模型未就绪时自动降级为零依赖轻量引擎，任何 openKylin 机器都能跑通。当提到搭建知识库、RAG、文档问答、本地向量检索、embedding、分块策略、BM25+向量混合召回、RRF、Rerank、幻觉处理、知识图谱、openKylin AI SDK 向量化时使用。
metadata:
  openclaw:
    os: ["linux"]
    requires:
      bins: ["python3"]
x-astron-category: ai
x-astron-runtime: linux
---

# ai-rag-build

> 一句话「用什么数据、用在什么方面」即可在 openKylin 上端到端构建本地 RAG 知识库
> 分类：skills/ai · 架构：x86_64 / ARM64 · 许可：MulanPSL-2.0

## 技能描述

用户只需用一句话说明「**用什么数据 + 用在什么方面**」，技能即可在 openKylin 上完成
**采集 → 分块 → 向量化 → 建库 → 双路召回 → 问答 → 报告** 的完整 RAG 构建流程，
并自动按用户水平（普通/高级）分级引导，给出每一步的配置理由与调优建议。

向量化与文本生成**首选 openKylin 原生 AI SDK 端侧模型**（768 维 gte-base，零云端依赖），
当环境未安装 AI SDK 或模型未就绪时自动降级为轻量本地引擎（BM25 + 字符 n-gram 向量，零系统依赖），
保证任何 openKylin 机器都能端到端跑通。

## 使用场景

- 把 openKylin 官方文档 / 社区资料 / 本地笔记建成可问答的知识库
- 为特定软件包、配置、运维 FAQ 搭建检索问答助手
- RAG 学习与面试备考：内置 6 份 RAG 知识样本
- 为高级用户提供可注入参数的进阶 RAG 搭建
- （可选）从文档抽取实体-关系三元组，构建知识图谱做多跳推理

## 触发词

RAG、知识库、向量检索、embedding、文档问答、混合检索、BM25、RRF、Rerank、chunk分块、知识图谱、本地部署、openKylin AI SDK

## 目标用户

- **普通用户**：不懂 RAG 技术，一句话说明数据与用途即可，技能给默认预设并全程讲解
- **高级用户**：描述中带技术参数（chunk/embedding/RRF/HNSW/Rerank/知识图谱），技能解析注入、校验并给技术级诊断

## 依赖技能

无外部技能依赖。仅需 python3（stdlib，零第三方包）。
可选增强：openKylin AI SDK（libkylin-coreai-embedding-dev）提供原生 768 维向量。

## 双人格自适应入口（intake）

用户输入 → 判定 persona → 产出结构化 `project_spec` 与引导深度 `guidance_depth`：

| 维度 | 普通用户（ordinary） | 高级用户（advanced） |
|---|---|---|
| 典型输入 | "我有一堆 openKylin 文档，想做个助手回答配置问题" | "chunk 512 重叠 64，BM25 0.4/向量 0.6，top_k 5，混合检索用RRF" |
| 判定依据 | 仅数据+用途，技术词 <2 | 出现 ≥2 个技术关键词（40+ 词表） |
| 配置来源 | 默认预设（presets） | 注入用户参数 + 合法性校验 |
| 引导深度 | `full`（逐步讲解） | `terse`（跳过基础，给进阶诊断） |

## 执行流程

```
输入「数据 + 用途」一句话
   ↓
[1] intake  双人格判定，产出 project_spec
   ↓
[2] collect 采集文档（目录/文件）
   ↓
[3] chunk   智能分块（标题-正文结构 + overlap 10-20%）
   ↓
[4] embed   向量化（首选 openKylin AI SDK 768维；未装降级轻量）
   ↓
[5] store   本地建库（sqlite3：文本+向量+元数据）
   ↓
[6] retrieve 双路召回 BM25 + 向量余弦（默认 RRF 排名融合 k=60，纯排名不依赖固定权重；可切换 weighted）
   ↓
[7] answer  生成式回答（首选 AI SDK 文本生成；未装降级抽取式，附引用来源）
   ↓
[8] report  Markdown 报告（画像/引擎/统计/命中分块/回答/来源/调优建议）
   ↓
RPA 层    Astron RPA 自动驱动：导入文档→建索引→测试问答→截图取证
```

## 内置知识样本（samples/）

| 文件 | 覆盖主题 |
|------|----------|
| rag-basics.md | RAG定义、三大缺陷、七步链路、vs微调 |
| rag-retrieval.md | 向量原理、ANN(HNSW/IVF/PQ)、混合检索+RRF、Rerank、Chunk策略、Embedding选型 |
| rag-advanced.md | 幻觉六策略、优化四招、Agentic RAG、工程落地 |
| rag-hallucination.md | 幻觉类型、处理组合、评估指标(RAGAS) |
| openkylin-system.md | 系统操作、AI子系统、Docker路径、UKUI工具 |
| openkylin-network.md | 网络配置、SSH、防火墙 |

## 依赖与引擎

| 组件 | 首选（路线①，需装 AI SDK） | 降级（路线②，零安装） |
|---|---|---|
| 向量化 | openKylin AI SDK `text_embedding`（768维 gte-base） | 字符 n-gram hashing 向量（256维） |
| 文本生成 | openKylin AI SDK `text_generate` / LLM Gateway | 抽取式回答（从命中分块抽句+来源） |
| 向量库 | sqlite3 本地持久化（零依赖） | 同左 |
| RPA | Astron Agent 原生 RPA 引擎 | headless 跑管线 + 报告输出 |
| 知识图谱 | 默认启用：三元组存储+图遍历（config.json `knowledge_graph.enabled`，可关） | 简单问答可关闭省时 |

## 输入 / 输出

- **输入**：`--mode full --data <文档目录|文件> --query "<问题>" [--out 报告目录]`
- **RPA入口**：`rag_rpa_entry.py :: main(data=<dir>, query="<问题>")`
- **输出**：Markdown 报告 + 本地索引库 `rag_index.db`

## 快速开始

```bash
cd scripts
python3 main.py --mode full --data ../samples --query "混合检索为什么用RRF" --out ../reports
cat ../reports/rag-builder-*.md
```

## 输出产物

1. **Markdown 报告**：含用户画像、引擎选择、统计、命中分块、回答、引用来源、调优建议
2. **本地索引库**：`rag_index.db`（sqlite3，含文本+向量+元数据+三元组）

## 注意事项

1. **原生 embedding 批量调用会超时**（AI runtime errCode 24），首次建库自动降级轻量引擎，日常问答不受影响；不要在模型加载后立即批量向量化
2. **config.json 中 Gateway API Key 留空时走抽取式回答**——从命中分块抽句+引用，不调云端 LLM
3. **samples/ 是演示数据**，生产环境替换为自己的文档目录，不要把 samples 当正式知识库
4. **AI SDK 端侧模型仅 x86 / ARM64 架构**；RISC-V / LoongArch 自动走降级引擎
5. **敏感信息请勿入库**；OCR 摄入图片为可选能力默认关闭
6. **知识图谱默认启用**（从分块抽实体-关系三元组，多跳问题走图遍历，结果写入报告）；如只想最快跑通简单问答，可在 config.json 中 `knowledge_graph.enabled: false` 关闭
7. **报告目录可重复运行**，每次生成带时间戳的新报告，不覆盖历史
8. 许可证：MulanPSL-2.0
