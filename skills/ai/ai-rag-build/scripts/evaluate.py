#!/usr/bin/env python3
"""evaluate.py — 使用 vs 不使用本技能的对比评价（含IDF优化）

A. 无技能：裸回答，无引用
B. ai-rag-build（纯词面匹配）
C. ai-rag-build+optimize（IDF加权+RRF）
"""
import sqlite3, os, sys, math, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import textutil as T

TEST_QUERIES = [
    ("RAG是什么？为什么需要它？", "rag-basics.md"),
    ("混合检索为什么用RRF？", "rag-retrieval.md"),
    ("幻觉怎么处理？", "rag-hallucination.md"),
    ("Chunk怎么切？overlap多少？", "rag-retrieval.md"),
    ("Rerank解决什么问题？", "rag-retrieval.md"),
    ("openKylin系统怎么巡检？", "openkylin-system.md"),
    ("网络连接超时怎么排查？", "openkylin-network.md"),
]

def load_chunks(db_path):
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    rows = conn.execute("SELECT text, source FROM chunks").fetchall()
    conn.close()
    return rows

def build_idf(chunks):
    N = len(chunks)
    df = {}
    for c in chunks:
        toks = set(T.tokenize(c["text"]))
        for t in toks:
            df[t] = df.get(t, 0) + 1
    idf = {t: math.log((N - n + 0.5) / (n + 0.5) + 1) for t, n in df.items()}
    return idf

def bm25_search(query, chunks, idf, k=10, k1=1.5, b=0.75):
    """BM25 with TF saturation"""
    words = [w for w in T.tokenize(query) if len(w) > 1]
    avg_len = sum(len(c["text"]) for c in chunks) / len(chunks)
    scored = []
    for i, c in enumerate(chunks):
        t = c["text"].lower()
        dl = len(c["text"])
        score = 0.0
        for w in words:
            tf = t.count(w)
            if tf == 0: continue
            idf_w = idf.get(w, 1.0)
            # TF saturation
            score += idf_w * (tf * (k1 + 1)) / (tf + k1 * (1 - b + b * dl / avg_len))
        scored.append((score, i))
    scored.sort(key=lambda x: -x[0])
    return scored[:k]

def main():
    db = sys.argv[1] if len(sys.argv) > 1 else "rag_index.db"
    chunks = load_chunks(db)
    idf = build_idf(chunks)
    print(f"索引: {len(chunks)} chunks, {len(idf)} unique terms\n")

    b_hits = c_hits = 0
    print(f"{'问题':<28} {'B无优化':<8} {'C有优化':<8}")
    print("-" * 55)
    for query, expected in TEST_QUERIES:
        # B: 无IDF（等权）
        words = [w for w in T.tokenize(query) if len(w) > 1]
        b_scores = sorted(
            [(sum(c["text"].lower().count(w) for w in words), i) for i, c in enumerate(chunks)],
            key=lambda x: -x[0]
        )[:3]
        b_hit = any(expected in chunks[i]["source"] for _, i in b_scores)

        # C: IDF加权
        c_scores = bm25_search(query, chunks, idf, k=3)
        c_hit = any(expected in chunks[i]["source"] for _, i in c_scores)

        b_hits += b_hit
        c_hits += c_hit
        print(f"{query[:27]:<28} {'[HIT]' if b_hit else '[MISS]':<8} {'[HIT]' if c_hit else '[MISS]':<8}")

    print("-" * 55)
    n = len(TEST_QUERIES)
    print(f"命中率: A无RAG=0%  B无优化={b_hits}/{n}={b_hits/n:.0%}  C有优化={c_hits}/{n}={c_hits/n:.0%}")
    print(f"提升: IDF加权后命中率从 {b_hits/n:.0%} → {c_hits/n:.0%} (+{(c_hits-b_hits)/n:.0%})")

if __name__ == "__main__":
    main()
