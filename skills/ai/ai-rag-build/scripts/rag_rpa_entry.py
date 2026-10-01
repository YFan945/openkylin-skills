#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
rag_rpa_entry.py — Astron RPA Script.module 入口
AstronRPA「Script.module 运行 Python 模块」原子通过 importlib 加载本模块并调用 main(**kwargs)。
入参:
  data   : 文档目录或文件列表（str 或 list[str]）
  query  : 测试问题（str）
  out    : 报告输出目录（str，可选，默认 ../reports）
返回: dict，含 ok/engine/docs/chunks/answer/report_path/error
"""
import os
import sys
import json

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)


def main(data=None, query="如何检查磁盘空间", out=None, **kwargs):
    """RPA 统一入口。供 AstronRPA Script.module 原子调用。"""
    result = {"ok": False, "engine": None, "docs": 0, "chunks": 0,
              "answer": "", "report_path": None, "error": None}
    try:
        import intake as IN
        import collect as C
        import chunk as CH
        import embed as E
        import store as S
        import retrieve as R
        import answer as A
        import report as RP

        cfg = IN.load_config()
        # 1) intake
        intake = IN.run_intake(query, cfg)
        spec = intake["project_spec"]
        params = spec["params"]

        # 2) collect
        if data is None:
            data = [os.path.join(HERE, "..", "samples")]
        if isinstance(data, str):
            data = [data]
        docs = C.collect(data)
        if not docs:
            result["error"] = "未采集到文本文档"
            return result

        # 3) chunk
        chunks = CH.chunk_docs(docs, params["chunk_size"], params["chunk_overlap"],
                               params["max_chars_per_chunk"])

        # 4) embed（原生优先，自动降级）
        embedder, engine_used = E.build_embedder(cfg, prefer_native=True)
        result["engine"] = engine_used

        # 5) store
        if out is None:
            out = os.path.join(HERE, "..", "reports")
        os.makedirs(out, exist_ok=True)
        db_path = os.path.abspath(os.path.join(out, cfg["output"]["db_path"]))
        store = S.Store(db_path)
        store.clear()
        store.add_chunks(chunks, embedder.embed)

        # 6) retrieve
        qvec = embedder.embed(query)
        allc = store.all_chunks()
        fused = R.retrieve(allc, qvec, query, params, embed_fn=None)
        top = R.top_k(fused, params["top_k"]) if hasattr(R, "top_k") else fused[:params["top_k"]]

        # 7) answer
        gen, gen_mode = A.build_answerer(cfg, prefer_native=True)
        ans = None
        if gen is not None and getattr(gen, "available", False):
            try:
                ans = gen.answer(query, [t["chunk"]["text"] for t in top])
            except Exception:
                ans = None
        if ans is None:
            gen_mode = "extractive"
            ans = A.extractive_answer(query, top)

        # 8) report
        report_path = RP.write_report(intake, engine_used, gen_mode, docs, chunks,
                                       fused, ans, params, out,
                                       os.path.join(out, "rag-builder-rpa.md"))
        result.update({
            "ok": True, "docs": len(docs), "chunks": len(chunks),
            "answer": ans["text"], "report_path": report_path,
        })
        store.close()
        return result
    except Exception as e:  # noqa
        result["error"] = f"{type(e).__name__}: {e}"
        return result


if __name__ == "__main__":
    r = main()
    print(json.dumps(r, ensure_ascii=False, indent=2))
