#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
retrieve.py — 双路召回（BM25 + 向量余弦）融合
BM25: 经典概率检索，关键词精确命中（词频参与打分）
向量: 轻量 hashing 向量余弦，语义近似
融合:
  - 默认 RRF（Reciprocal Rank Fusion）: score = Σ 1/(k+rank)，k=60，
    只用排名、不依赖固定权重，生产级更稳。
  - 可选 weighted: 归一化后按 bm25_weight/vector_weight 加权求和（历史兼容）。
融合方式由 project_spec.params.fusion 控制（rrf / weighted）。
"""
import math

from textutil import tokenize


def _bm25_index(chunks):
    """构建词频索引。返回 {token: doc_count} 与每 chunk 词频表（Counter）。"""
    from collections import Counter
    df = {}
    doc_tokens = []
    for c in chunks:
        toks = Counter(tokenize(c["text"]))
        doc_tokens.append(toks)
        for t in toks:
            df[t] = df.get(t, 0) + 1
    N = len(chunks)
    return N, df, doc_tokens


def _bm25_scores(query_tokens, N, df, doc_tokens, avgdl, k1=1.5, b=0.75):
    scores = [0.0] * N
    for i, toks in enumerate(doc_tokens):
        # dl = 真实词数（含重复），与 avgdl 口径一致
        dl = max(sum(toks.values()), 1)
        for t in query_tokens:
            tf = toks.get(t, 0)
            if tf <= 0:
                continue
            n = df.get(t, 0)
            idf = math.log((N - n + 0.5) / (n + 0.5) + 1)
            scores[i] += idf * (tf * (k1 + 1)) / (tf + k1 * (1 - b + b * dl / max(avgdl, 1)))
    return scores


def _rrf_scores(bm25_scores, vec_scores, k=60):
    """Reciprocal Rank Fusion：按两路分数降序排名，score(d) = Σ 1/(k+rank(d))。

    只用排名不用分数，天然无量纲、无需调权重。相同分数按稳定序并列计名次。
    """
    n = len(bm25_scores)
    if n == 0:
        return []
    order_b = sorted(range(n), key=lambda i: -bm25_scores[i])
    order_v = sorted(range(n), key=lambda i: -vec_scores[i])
    rrf = [0.0] * n
    for rank, i in enumerate(order_b, start=1):
        rrf[i] += 1.0 / (k + rank)
    for rank, i in enumerate(order_v, start=1):
        rrf[i] += 1.0 / (k + rank)
    return rrf


def _norm(xs):
    mx = max(xs) if xs else 0.0
    return [x / mx if mx > 0 else 0.0 for x in xs]


def retrieve(chunks, query_vec, query_text, params, embed_fn=None):
    """返回 [{"chunk":..., "score":..., "bm25":..., "vec":..., "fusion":...}] 已排序"""
    if not chunks:
        return []
    N, df, doc_tokens = _bm25_index(chunks)
    avgdl = sum(sum(t.values()) for t in doc_tokens) / max(N, 1)
    q_tokens = set(tokenize(query_text))

    from embed import cosine
    bm25 = _bm25_scores(q_tokens, N, df, doc_tokens, avgdl)
    vec_scores = [cosine(query_vec, c.get("vector", [])) for c in chunks]

    fusion = params.get("fusion", "rrf")
    bm25_n = _norm(bm25)
    vec_n = _norm(vec_scores)
    if fusion == "weighted":
        wb = params.get("bm25_weight", 0.4)
        wv = params.get("vector_weight", 0.6)
        fused = [{"chunk": c, "score": wb * bn + wv * vn,
                  "bm25": bn, "vec": vn, "fusion": "weighted"}
                 for c, bn, vn in zip(chunks, bm25_n, vec_n)]
    else:
        rrf_k = int(params.get("rrf_k", 60))
        rrf = _rrf_scores(bm25, vec_scores, k=rrf_k)
        fused = [{"chunk": c, "score": s, "bm25": bn, "vec": vn,
                  "fusion": "rrf", "rrf": s}
                 for c, s, bn, vn in zip(chunks, rrf, bm25_n, vec_n)]
    fused.sort(key=lambda x: x["score"], reverse=True)
    return fused


def top_k(fused, k):
    return fused[:k]
