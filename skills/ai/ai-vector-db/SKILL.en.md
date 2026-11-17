---
name: ai-vector-db
description: Vector database selection and management. Choose sqlite/FAISS/Milvus/Qdrant by scale, tune HNSW/IVF/PQ params, manage index updates, diagnose slow retrieval.
---

# ai-vector-db — Vector DB Selection & Management

> Which vector DB? HNSW params? Index updates? Slow retrieval?

## Description

As RAG scales up, vector DB becomes the bottleneck. This skill helps choose DB (sqlite → Milvus), tune index params (HNSW/IVF/PQ), manage updates (full/incremental/dual-write), and diagnose performance.

## Use Cases

- "Which vector DB?"
- "HNSW M and ef_construction?"
- "How to update index when docs change?"
- "Vector search too slow"
- "Memory usage too high"

## openKylin Notes

openKylin 3.0 ships `kylin-ai-vector-engine`. Default zero-dependency sqlite3; upgrade when scale justifies.

## Quick Start

```bash
python3 scripts/choose.py --chunks 50000 --arch x86_64
python3 scripts/benchmark.py --db rag_index.db
```

## Notes

1. Don't over-engineer: sqlite3 handles <100k chunks
2. Memory = chunks × dim × 4 bytes
3. HNSW build is one-time cost
4. RISC-V/LoongArch use sqlite3 fallback
