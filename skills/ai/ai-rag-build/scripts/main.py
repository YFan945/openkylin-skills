#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
main.py — openkylin-rag-builder 编排入口
用法:
  python3 main.py --mode full  --data <目录/文件> --query "问题"
  python3 main.py --mode intake --text "一句话描述数据与用途"
  python3 main.py --mode query  --query "问题"
流程: intake(双人格) -> collect -> chunk -> embed(可插拔) -> store -> retrieve -> answer -> report
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)


def load_config():
    for cand in (os.path.join(HERE, "config.json"),
                 os.path.join(os.path.dirname(HERE), "config.json")):
        if os.path.exists(cand):
            with open(cand, "r", encoding="utf-8") as f:
                return json.load(f)
    raise FileNotFoundError("找不到 config.json")


def cmd_full(args, cfg):
    import collect as C
    import chunk as CH
    import embed as E
    import store as S
    import retrieve as R
    import answer as A
    import report as RP
    import intake as IN
    import graph as G

    # 1) 双人格 intake
    intake = IN.run_intake(args.query, cfg)
    spec = intake["project_spec"]
    params = spec["params"]

    # 0b) full 模式必须给 --data（友好报错而非 TypeError）
    if not args.data:
        print("!! --mode full 需要 --data <目录/文件> 指定知识库来源，例如:")
        print("   python3 main.py --mode full --data ../samples --query \"RAG 是什么\"")
        sys.exit(2)

    # 2) 采集 + 分块
    docs = C.collect(args.data)
    if not docs:
        print("!! 未采集到任何文本文档，请检查 --data 路径")
        sys.exit(2)
    chunks = CH.chunk_docs(docs, params["chunk_size"], params["chunk_overlap"],
                           params["max_chars_per_chunk"])

    # 3) 向量化引擎（可插拔：AI SDK 原生 / 轻量降级）
    embedder, engine_used = E.build_embedder(cfg, prefer_native=not args.no_native)

    # 4) 建库（清空重建）
    os.makedirs(args.out, exist_ok=True)
    db_path = os.path.abspath(os.path.join(args.out, cfg["output"]["db_path"]))
    store = S.Store(db_path)
    store.clear()
    store.add_chunks(chunks, embedder.embed)
    n = store.count()

    # 4b) 知识图谱（可选，从分块抽三元组；重建前先 clear 防跨轮次累积）
    kg_enabled = cfg.get("engines", {}).get("knowledge_graph", {}).get("enabled", False)
    kg = None
    kg_triples = 0
    if kg_enabled:
        kg = G.KnowledgeGraph(db_path)
        kg.clear()
        kg_triples = kg.build(chunks)
        print(f"  知识图谱   : {kg_triples} 三元组已建")

    # 5) 查询：向量化 query + 双路检索
    qvec = embedder.embed(args.query)
    allc = store.all_chunks()
    fused = R.retrieve(allc, qvec, args.query, params, embedder.embed)
    top = R.top_k(fused, params["top_k"])

    # 5b) 知识图谱多跳遍历（如果启用）
    graph_context = []
    if kg is not None and kg_triples > 0:
        # 优先用 query 中命中的图谱实体；否则退回中文 2-6 字片段
        import re as _re
        ents = kg.entities()
        q_ents = [e for e in ents if e and e in args.query]
        if not q_ents:
            q_ents = list(set(_re.findall(r"[\u4e00-\u9fa5]{2,6}", args.query)))
        graph_context = kg.traverse(list(q_ents), max_hops=2)
        if graph_context:
            print(f"  图谱遍历   : {len(graph_context)} 条关系路径")

    # 6) 回答（AI SDK 原生 > openKylin LLM Gateway > 抽取式，逐级回退）
    gen, gen_mode = A.build_answerer(cfg, prefer_native=not args.no_native)
    ans = None
    if gen is not None and gen.available:
        try:
            # 传给生成器的是 top chunks（含 source/heading），生成式回答据此附引用来源
            ans = gen.answer(args.query, [t["chunk"] for t in top])
        except Exception as e:  # noqa
            print(f"  [warn] 生成引擎 {gen_mode} 失败({e})，回退抽取式回答")
            ans = None
    if ans is None:
        gen_mode = "extractive"
        ans = A.extractive_answer(args.query, top)

    # 7) 报告（图谱路径与回答并列作为补充上下文）
    os.makedirs(args.out, exist_ok=True)
    ts = RP._ts()
    report_path = os.path.join(args.out, cfg["output"]["report_name"].replace("{ts}", ts))
    RP.write_report(intake, engine_used, gen_mode, docs, chunks, top, ans, params,
                    os.path.abspath(args.data[0]) if args.data else "", report_path,
                    graph_context=graph_context or None)

    print("=" * 60)
    print("openKylin RAG 构建完成 [OK]")
    print(f"  persona    : {spec['persona']} (guidance={intake['guidance_depth']})")
    print(f"  文档/分块  : {len(docs)} / {n}")
    print(f"  向量引擎   : {engine_used}")
    print(f"  生成引擎   : {gen_mode}")
    print(f"  问题       : {args.query}")
    print("-" * 60)
    print("  回答:")
    print("  " + ans["text"].replace("\n", "\n  "))
    print("-" * 60)
    print(f"  报告: {report_path}")
    print("=" * 60)


def cmd_intake(args, cfg):
    import intake as IN
    r = IN.run_intake(args.text, cfg)
    print(json.dumps(r, ensure_ascii=False, indent=2))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["full", "intake"], required=True)
    ap.add_argument("--data", nargs="+", help="文档目录或文件（full 模式必填）")
    ap.add_argument("--query", default="如何配置 openKylin 网络")
    ap.add_argument("--out", default=".")
    ap.add_argument("--text", help="一句话描述（intake 模式）")
    ap.add_argument("--no-native", action="store_true", help="强制用轻量引擎(路线②)")
    args = ap.parse_args()
    cfg = load_config()
    if args.mode == "full":
        cmd_full(args, cfg)
    else:
        cmd_intake(args, cfg)


if __name__ == "__main__":
    main()
