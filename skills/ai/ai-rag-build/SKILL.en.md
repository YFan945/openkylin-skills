---
name: ai-rag-build
description: One sentence "what data + what purpose" to build a local RAG knowledge base on openKylin end-to-end: collect → smart chunking → native AI SDK 768-dim embedding → sqlite index → BM25+vector hybrid recall → RRF fusion → cited QA → Markdown report. Auto-adapts guidance depth to user level (ordinary/advanced). Falls back to zero-dependency lightweight engine when native models unavailable.
metadata:
  openclaw:
    os: ["linux"]
    requires:
      bins: ["python3"]
x-astron-category: ai
x-astron-runtime: linux
---

# ai-rag-build

> One sentence: "what data, what purpose" → end-to-end local RAG on openKylin
> Category: skills/ai · Arch: x86_64 / ARM64 · License: MulanPSL-2.0

## Description

User provides one sentence about "what data + what purpose", and the skill completes the full RAG pipeline: collect → chunk → embed → index → hybrid recall → answer → report. Guidance depth adapts automatically to user expertise level.

Embedding uses openKylin native AI SDK (768-dim gte-base) when available; falls back to zero-dependency lightweight engine (BM25 + char n-gram vectors) so any openKylin machine works.

## Use Cases

- Build a Q&A knowledge base from openKylin docs / community materials / local notes
- Package specific config / ops FAQ as a searchable assistant
- RAG study and interview prep (6 built-in sample docs)
- Advanced users can inject chunk/embedding/RRF parameters directly
- Optional: knowledge graph from document triples for multi-hop reasoning

## Trigger Words

RAG, knowledge base, vector search, embedding, document Q&A, hybrid search, BM25, RRF, Rerank, chunking, knowledge graph, local deployment, openKylin AI SDK

## Dependencies

None. Only python3 stdlib. Optional: openKylin AI SDK for native 768-dim embeddings.

## Execution Flow

```
Input "data + purpose"
  → intake    persona detection → project_spec
  → collect   gather documents
  → chunk     heading-aware split (overlap 10-20%)
  → embed     native 768-dim / fallback
  → store     sqlite3 persistence
  → retrieve  BM25 + vector RRF hybrid
  → answer    generative / extractive fallback, with citations
  → report    Markdown report
```

## Quick Start

```bash
cd scripts
python3 main.py --mode full --data ../samples --query "why RRF" --out ../reports
cat ../reports/rag-builder-*.md
```

## Output

1. Markdown report (persona, engine, stats, hit chunks, answer, citations, tuning tips)
2. Local index: `rag_index.db` (sqlite3 with text + vectors + metadata + triples)

## Notes

1. Native embedding batch calls may timeout (AI runtime errCode 24) — auto-fallback, don't batch immediately after model load
2. Empty Gateway API Key → extractive answer (no cloud LLM)
3. samples/ are demo data; replace with your own docs for production
4. Native models: x86/ARM64 only; RISC-V/LoongArch auto-fallback
5. Knowledge graph disabled by default; enable in config.json
