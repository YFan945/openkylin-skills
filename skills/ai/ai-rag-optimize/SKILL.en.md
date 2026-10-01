---
name: ai-rag-optimize
description: Diagnose and optimize RAG retrieval quality. When user says answers are irrelevant, recall is low, hybrid search weights need tuning, rerank needed, chunk size wrong, hallucination. Locates problem in pipeline and gives actionable fixes.
---

# ai-rag-optimize — RAG Retrieval Diagnose & Optimize

> RAG built but results poor? Diagnose which stage fails and get fixes.

## Description

After RAG runs, the most common issue is not "it doesn't work" but "answers are wrong". This skill diagnoses which pipeline stage fails (chunking → embedding → recall → rerank → generation) and provides concrete optimization.

## Use Cases

- "RAG answers are irrelevant"
- "Hybrid search weights how to tune?"
- "Chunk size what?"
- "Rerank needed?"
- "Hallucination how to reduce?"

## Dependencies

- `ai-rag-build` (RAG system to optimize)
- python3 stdlib only

## Quick Start

```bash
python3 scripts/diagnose.py --db rag_index.db --query "your question"
python3 scripts/optimize.py --symptom "hallucination"
```

## Notes

1. Optimize top-down: chunk first, then recall, then generation — don't change all at once
2. Change one variable at a time
3. Use RRF over fixed weights
4. Rerank only top-20 candidates
