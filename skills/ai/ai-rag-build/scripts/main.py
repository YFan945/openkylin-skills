#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
main.py 鈥?ai-rag-build 缂栨帓鍏ュ彛
鐢ㄦ硶:
  python3 main.py --mode full  --data <鐩綍/鏂囦欢> --query "闂"
  python3 main.py --mode intake --text "涓€鍙ヨ瘽鎻忚堪鏁版嵁涓庣敤閫?
  python3 main.py --mode query  --query "闂"
娴佺▼: intake(鍙屼汉鏍? -> collect -> chunk -> embed(鍙彃鎷? -> store -> retrieve -> answer -> report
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
    raise FileNotFoundError("鎵句笉鍒?config.json")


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

    # 1) 鍙屼汉鏍?intake
    intake = IN.run_intake(args.query, cfg)
    spec = intake["project_spec"]
    params = spec["params"]

    # 2) 閲囬泦 + 鍒嗗潡
    docs = C.collect(args.data)
    if not docs:
        print("!! 鏈噰闆嗗埌浠讳綍鏂囨湰鏂囨。锛岃妫€鏌?--data 璺緞")
        sys.exit(2)
    chunks = CH.chunk_docs(docs, params["chunk_size"], params["chunk_overlap"],
                           params["max_chars_per_chunk"])

    # 3) 鍚戦噺鍖栧紩鎿庯紙鍙彃鎷旓細AI SDK 鍘熺敓 / 杞婚噺闄嶇骇锛?    embedder, engine_used = E.build_embedder(cfg, prefer_native=not args.no_native)

    # 4) 寤哄簱锛堟竻绌洪噸寤猴級
    os.makedirs(args.out, exist_ok=True)
    db_path = os.path.abspath(os.path.join(args.out, cfg["output"]["db_path"]))
    store = S.Store(db_path)
    store.clear()
    store.add_chunks(chunks, embedder.embed)
    n = store.count()

    # 4b) 鐭ヨ瘑鍥捐氨锛堝彲閫夛紝浠庡垎鍧楁娊涓夊厓缁勶級
    kg_enabled = cfg.get("engines", {}).get("knowledge_graph", {}).get("enabled", False)
    kg = None
    kg_triples = 0
    if kg_enabled:
        kg = G.KnowledgeGraph(db_path)
        kg_triples = kg.build(chunks)
        print(f"  鐭ヨ瘑鍥捐氨   : {kg_triples} 涓夊厓缁勫凡寤?)

    # 5) 鏌ヨ锛氬悜閲忓寲 query + 鍙岃矾妫€绱?    qvec = embedder.embed(args.query)
    allc = store.all_chunks()
    fused = R.retrieve(allc, qvec, args.query, params, embedder.embed)
    top = R.top_k(fused, params["top_k"])

    # 5b) 鐭ヨ瘑鍥捐氨澶氳烦閬嶅巻锛堝鏋滃惎鐢級
    graph_context = []
    if kg is not None and kg_triples > 0:
        # 浠?query 涓彁鍙栧彲鑳界殑瀹炰綋锛堢畝鍗曪細2-4瀛椾腑鏂囪瘝锛?        import re as _re
        q_ents = set(_re.findall(r"[\u4e00-\u9fa5]{2,6}", args.query))
        graph_context = kg.traverse(list(q_ents), max_hops=2)
        if graph_context:
            print(f"  鍥捐氨閬嶅巻   : {len(graph_context)} 鏉″叧绯昏矾寰?)

    # 6) 鍥炵瓟锛圓I SDK 鍘熺敓 > openKylin LLM Gateway > 鎶藉彇寮忥紝閫愮骇鍥為€€锛?    gen, gen_mode = A.build_answerer(cfg, prefer_native=not args.no_native)
    ans = None
    if gen is not None and gen.available:
        try:
            ans = gen.answer(args.query, [t["chunk"]["text"] for t in top])
        except Exception as e:  # noqa
            print(f"  [warn] 鐢熸垚寮曟搸 {gen_mode} 澶辫触({e})锛屽洖閫€鎶藉彇寮忓洖绛?)
            ans = None
    if ans is None:
        gen_mode = "extractive"
        ans = A.extractive_answer(args.query, top)

    # 7) 鎶ュ憡
    os.makedirs(args.out, exist_ok=True)
    ts = RP._ts()
    report_path = os.path.join(args.out, cfg["output"]["report_name"].replace("{ts}", ts))
    RP.write_report(intake, engine_used, gen_mode, docs, chunks, top, ans, params,
                    os.path.abspath(args.data[0]) if args.data else "", report_path)

    print("=" * 60)
    print("openKylin RAG 鏋勫缓瀹屾垚 鉁?)
    print(f"  persona    : {spec['persona']} (guidance={intake['guidance_depth']})")
    print(f"  鏂囨。/鍒嗗潡  : {len(docs)} / {n}")
    print(f"  鍚戦噺寮曟搸   : {engine_used}")
    print(f"  鐢熸垚寮曟搸   : {gen_mode}")
    print(f"  闂       : {args.query}")
    print("-" * 60)
    print("  鍥炵瓟:")
    print("  " + ans["text"].replace("\n", "\n  "))
    print("-" * 60)
    print(f"  鎶ュ憡: {report_path}")
    print("=" * 60)


def cmd_intake(args, cfg):
    import intake as IN
    r = IN.run_intake(args.text, cfg)
    print(json.dumps(r, ensure_ascii=False, indent=2))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["full", "intake"], required=True)
    ap.add_argument("--data", nargs="+", help="鏂囨。鐩綍鎴栨枃浠讹紙full 妯″紡蹇呭～锛?)
    ap.add_argument("--query", default="濡備綍閰嶇疆 openKylin 缃戠粶")
    ap.add_argument("--out", default=".")
    ap.add_argument("--text", help="涓€鍙ヨ瘽鎻忚堪锛坕ntake 妯″紡锛?)
    ap.add_argument("--no-native", action="store_true", help="寮哄埗鐢ㄨ交閲忓紩鎿?璺嚎鈶?")
    args = ap.parse_args()
    cfg = load_config()
    if args.mode == "full":
        cmd_full(args, cfg)
    else:
        cmd_intake(args, cfg)


if __name__ == "__main__":
    main()
