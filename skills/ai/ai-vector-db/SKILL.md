---
name: ai-vector-db
description: 向量数据库选型与管理。当用户问"用什么向量库好""HNSW参数怎么调""索引怎么更新""向量检索慢怎么办""内存占用多少"时使用。结合 openKylin 原生 kylin-ai-vector-engine 和本地 sqlite3，覆盖选型、索引参数、更新策略、性能诊断。
metadata:
  openclaw:
    os: ["linux"]
    requires:
      bins: ["python3"]
x-astron-category: ai
x-astron-runtime: linux
---

# ai-vector-db — 向量数据库选型与管理

> 向量库怎么选、参数怎么调、索引怎么更新、慢了怎么排查
> 分类：skills/ai · 许可：MulanPSL-2.0

## 技能描述

RAG 搭到一定规模后，向量库成为瓶颈。本技能帮你选型（从 sqlite 到 Milvus）、调索引参数（HNSW/IVF/PQ）、管理索引更新策略（全量/增量/双写）、诊断性能问题。结合 openKylin 原生 `kylin-ai-vector-engine`，默认用零依赖 sqlite3，规模上来再升级。

## 使用场景

- "向量库选 sqlite 还是 FAISS 还是 Milvus？"
- "HNSW 的 M 和 ef_construction 设多少？"
- "文档更新了，索引怎么同步？"
- "向量检索太慢了怎么优化？"
- "内存占用太大了怎么办？"

## 触发词

向量数据库、vector db、FAISS、Milvus、Qdrant、HNSW、IVF、PQ乘积量化、索引更新、增量索引、向量检索性能、kylin-ai-vector-engine

## 依赖技能

- `ai-rag-build`：RAG 搭建（本技能管理其中的向量存储层）
- 仅需 python3 stdlib

## openKylin 环境说明

openKylin 3.0 自带 AI 子系统包含 `kylin-ai-vector-engine` 包，提供端侧向量检索能力。本技能默认使用 sqlite3 零依赖方案，无需安装额外向量库；数据量超过百万级时再考虑独立向量库。

## 选型决策

| 方案 | 适合规模 | 部署 | openKylin 支持 |
|------|----------|------|---------------|
| sqlite3（默认） | <10万chunk | 零依赖 | ✅ 内置 |
| openKylin AI SDK vector engine | <100万chunk | 随AI子系统 | ✅ kylin-ai-vector-engine |
| FAISS | <1000万chunk | pip安装 | 需额外装 |
| Milvus | 亿级 | Docker集群 | 需额外部署 |
| Qdrant | 千万级 | 单二进制 | 需额外部署 |

**推荐路径**：sqlite3 起步 → 数据量上来后切 openKylin AI SDK 向量引擎 → 再大规模才考虑 Milvus。

## 索引参数调优

### HNSW（默认推荐）

| 参数 | 默认 | 作用 | 调大效果 |
|------|------|------|----------|
| M | 16 | 每节点邻居数 | 图更密，召回更高，内存更大 |
| ef_construction | 200 | 建图搜索宽度 | 图质量更高，建图更慢 |
| ef_search | 50 | 查询时搜索宽度 | 召回更高，查询更慢 |

经验：M=16, ef_construction=200 是性价比甜点。追求召回调 M=32, ef_search=100。

### IVF（超大规模）

| 参数 | 作用 |
|------|------|
| nlist | 聚类簇数，约 sqrt(N) |
| nprobe | 查询时搜几个簇，越大越准越慢 |

### PQ（省内存）

乘积量化把向量压缩，256维→32字节。精度有损，但内存省8倍。

## 索引更新策略

| 策略 | 适用 | 优缺点 |
|------|------|--------|
| 全量重建 | 日级更新 | 简单，但慢；百万级需分钟 |
| 增量更新 | 实时更新 | 只重新embed变更文档，快但复杂 |
| 双写 | 零停机切换 | 新旧索引同时写，切换时无停机 |

## 性能诊断

```bash
# 检查向量检索耗时
python3 scripts/benchmark.py --db rag_index.db --n 100
```

输出：平均检索延迟、P95、召回率参考。

## 命令

```bash
# 选型建议
python3 scripts/choose.py --chunks 50000 --arch x86_64

# 索引性能基准
python3 scripts/benchmark.py --db rag_index.db
```

## 输出产物

1. **选型建议**：推荐方案 + 理由
2. **参数推荐**：HNSW/IVF 参数值
3. **性能报告**：延迟、内存、召回参考

## 注意事项

1. **不要过早优化**：10万chunk以内 sqlite3 完全够用，不要上来就上 Milvus
2. **维度越高内存越大**：768维×10万向量≈300MB，1024维≈400MB；评估内存时算上向量原始大小
3. **HNSW 建图是一次性成本**：ef_construction 调大建图慢但查询快，建图后不再改
4. **openKylin RISC-V/LoongArch 无原生向量引擎**，走 sqlite3 轻量方案
5. 许可证：MulanPSL-2.0
