#!/usr/bin/env python3
"""diagnose.py — RAG 召回质量诊断

分析一个已有 RAG 索引，判断问题出在哪一环。
用法: python3 diagnose.py --db rag_index.db --query "你的问题"
"""
import argparse, sqlite3, sys, math, os

def load_db(db_path):
    if not os.path.exists(db_path):
        print(f"[!] 索引不存在: {db_path}")
        sys.exit(1)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn

def stats(conn):
    c = conn.cursor()
    total = c.execute("SELECT COUNT(*) FROM chunks").fetchone()[0]
    docs = c.execute("SELECT COUNT(DISTINCT source) FROM chunks").fetchone()[0]
    lens = [r[0] for r in c.execute("SELECT LENGTH(text) FROM chunks").fetchall()]
    avg = sum(lens)/len(lens) if lens else 0
    mn, mx = (min(lens), max(lens)) if lens else (0,0)
    print(f"[索引统计] {docs} 文档, {total} 分块")
    print(f"  chunk长度: 平均{avg:.0f}字, 最小{mn}, 最大{mx}")
    if avg < 100:
        print("  ⚠ chunk 太小（<100字），可能丢失上下文 → 建议增大 chunk_size")
    if avg > 1500:
        print("  ⚠ chunk 太大（>1500字），可能信息稀释 → 建议减小 chunk_size")
    return total, docs

def check_query(conn, query, top_k=5):
    """简单 BM25-like 召回检查"""
    words = [w for w in query.lower().split() if len(w) > 1]
    c = conn.cursor()
    rows = c.execute("SELECT text, source FROM chunks").fetchall()
    scored = []
    for r in rows:
        text_l = r["text"].lower()
        score = sum(text_l.count(w) for w in words)
        if score > 0:
            scored.append((score, r["source"], r["text"][:100]))
    scored.sort(reverse=True)
    print(f"\n[查询] '{query}'")
    print(f"  命中 {len(scored)} 个chunk (top{top_k}):")
    for i, (s, src, preview) in enumerate(scored[:top_k], 1):
        print(f"  {i}. score={s} [{src}] {preview}...")
    if not scored:
        print("  ✗ 零命中！可能原因：")
        print("    - 文档里没有这些关键词 → 换同义词/近义词再试")
        print("    - 分块把关键词拆开了 → 增大 overlap")
        print("    - 纯向量召回但向量模型不匹配 → 检查embedding模型")
    elif len(scored) < top_k:
        print(f"  ⚠ 命中数 < top_k({top_k})，召回覆盖不足 → 减小top_k或加多路召回")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", required=True, help="rag_index.db 路径")
    ap.add_argument("--query", required=True, help="测试查询")
    ap.add_argument("--top-k", type=int, default=5)
    args = ap.parse_args()

    conn = load_db(args.db)
    print("="*50)
    stats(conn)
    print("="*50)
    check_query(conn, args.query, args.top_k)
    print("\n" + "="*50)
    print("诊断完成。根据上方提示定位问题环节，参考 SKILL.md 诊断流程。")

if __name__ == "__main__":
    main()
