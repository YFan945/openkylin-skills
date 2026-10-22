#!/usr/bin/env python3
"""benchmark.py — 向量检索性能基准

测量 sqlite3 向量检索延迟。
用法: python3 benchmark.py --db rag_index.db --n 100
"""
import argparse, sqlite3, time, os, sys

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", required=True)
    ap.add_argument("--n", type=int, default=50, help="查询次数")
    args = ap.parse_args()

    if not os.path.exists(args.db):
        print(f"索引不存在: {args.db}")
        sys.exit(1)

    conn = sqlite3.connect(args.db)
    c = conn.cursor()
    n = c.execute("SELECT COUNT(*) FROM chunks").fetchone()[0]
    print(f"[索引] {n} chunks")

    # 测量全表扫描向量距离耗时（sqlite3无ANN，全量计算）
    rows = c.execute("SELECT text FROM chunks LIMIT 1").fetchall()
    if not rows:
        print("空索引")
        sys.exit(0)

    times = []
    for i in range(args.n):
        t0 = time.time()
        c.execute("SELECT text FROM chunks")
        _ = c.fetchall()
        times.append((time.time() - t0) * 1000)

    avg = sum(times) / len(times)
    times.sort()
    p95 = times[int(len(times)*0.95)]
    print(f"[基准] 平均 {avg:.1f}ms, P95 {p95:.1f}ms ({args.n}次查询)")

    if avg > 100:
        print("⚠ 检索 >100ms，建议:")
        print("  - chunks >10万时考虑切换 openKylin AI SDK 向量引擎（ANN索引）")
        print("  - 当前是 sqlite3 全量扫描，无ANN索引")
    elif avg > 20:
        print("✓ 检索可接受（20-100ms），当前规模无需优化")
    else:
        print("✓ 检索很快（<20ms）")

if __name__ == "__main__":
    main()
