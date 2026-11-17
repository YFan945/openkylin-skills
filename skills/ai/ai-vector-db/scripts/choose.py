#!/usr/bin/env python3
"""choose.py — 向量库选型建议

根据数据规模和架构给出推荐。
用法: python3 choose.py --chunks 50000 --arch x86_64
"""
import argparse

def recommend(n_chunks, arch):
    dim = 768  # openKylin gte-base
    mem_mb = n_chunks * dim * 4 / 1024 / 1024
    print(f"[规模] {n_chunks} chunks × {dim}维 ≈ {mem_mb:.0f}MB 向量内存")
    print()

    if n_chunks < 100000:
        print("推荐: sqlite3（默认）")
        print("  理由: 零依赖，查询<10ms，openKylin内置")
    elif n_chunks < 1000000 and arch in ("x86_64", "arm64"):
        print("推荐: openKylin AI SDK vector engine (kylin-ai-vector-engine)")
        print("  理由: 随AI子系统，原生768维，无需额外部署")
    elif n_chunks < 10000000:
        print("推荐: FAISS / Qdrant")
        print("  理由: 千万级规模，需额外安装")
    else:
        print("推荐: Milvus 集群")
        print("  理由: 亿级，分布式持久化")

    print()
    print("HNSW 参数建议:")
    print(f"  M=16, ef_construction=200, ef_search=50  (默认甜点)")
    if n_chunks > 100000:
        print(f"  追求召回: M=32, ef_search=100")
    if mem_mb > 500:
        print(f"  内存紧张: 考虑 PQ 压缩 (省~8x内存，精度有损)")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--chunks", type=int, required=True)
    ap.add_argument("--arch", default="x86_64")
    args = ap.parse_args()
    recommend(args.chunks, args.arch)

if __name__ == "__main__":
    main()
