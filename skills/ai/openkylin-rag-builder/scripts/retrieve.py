#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
retrieve.py — 双路召回（BM25 + 向量余弦）加权融合
BM25: 经典概率检索，关键词精确命中
向量: 轻量 hashing 向量余弦，语义近似
融合权重来自 project_spec.params (bm25_weight / vector_weight)
"""
import math

from textutil import tokenize


def _bm25_index(chunks):
    """构建词频索引。返回 {token: [doc_positions]} 与每 chunk 词袋。"""
    df = {}
    doc_tokens = []
    for c in chunks:
        toks = set(tokenize(c["text"]))
        doc_tokens.append(toks)
        for t in toks:
            df[t] = df.get(t, 0) + 1
    N = len(chunks)
    return N, df, doc_tokens


def _bm25_scores(query_tokens, N, df, doc_tokens, avgdl, k1=1.5, b=0.75):
    scores = [0.0] * N
    for i, toks in enumerate(doc_tokens):
        dl = max(len(toks), 1)
        for t in query_tokens:
            if t in toks:
                n = df.get(t, 0)
                idf = math.log((N - n + 0.5) / (n + 0.5) + 1)
                tf = 1.0
                scores[i] += idf * (tf * (k1 + 1)) / (tf + k1 * (1 - b + b * dl / max(avgdl, 1)))
    return scores


def retrieve(chunks, query_vec, query_text, params, embed_fn):
    """返回 [{"chunk":..., "score":..., "bm25":..., "vec":...}] 已排序"""
    if not chunks:
        return []
    N, df, doc_tokens = _bm25_index(chunks)
    avgdl = sum(len(t) for t in doc_tokens) / max(N, 1)
    q_tokens = set(tokenize(query_text))

    from embed import cosine
    bm25 = _bm25_scores(q_tokens, N, df, doc_tokens, avgdl)
    vecs = [c["vector"] for c in chunks]
    vec_scores = [cosine(query_vec, v) for v in vecs]

    wb = params.get("bm25_weight", 0.4)
    wv = params.get("vector_weight", 0.6)
    # 归一化两个子分数到 [0,1]
    bmax = max(bm25) if bm25 else 0
    vmax = max(vec_scores) if vec_scores else 0
    fused = []
    for i, c in enumerate(chunks):
        bn = (bm25[i] / bmax) if bmax > 0 else 0.0
        vn = (vec_scores[i] / vmax) if vmax > 0 else 0.0
        fused.append({"chunk": c, "score": wb * bn + wv * vn, "bm25": bn, "vec": vn})
    fused.sort(key=lambda x: x["score"], reverse=True)
    return fused


def top_k(fused, k):
    return fused[:k]
