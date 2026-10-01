#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
report.py 鈥?鐢熸垚 Markdown 鎶ュ憡
鍖呭惈锛歩ntake 鍒ゅ畾銆佸紩鎿庨€夋嫨銆佺绾跨粺璁°€佸懡涓垎鍧椼€佸洖绛斾笌鏉ユ簮銆佽川閲忔寚鏍囥€佽皟浼樺缓璁€?"""
import datetime


def _ts():
    return datetime.datetime.now().strftime("%Y-%m-%d_%H-%M-%S")


def gen_report(intake, engine_used, gen_mode, docs, chunks, fused, answer, params, corpus_dir):
    lines = []
    spec = intake["project_spec"]
    lines.append("# openKylin RAG 鏋勫缓鎶ュ憡")
    lines.append("")
    lines.append(f"- 鐢熸垚鏃堕棿: {_ts()}")
    lines.append(f"- 鎶€鑳? ai-rag-build v0.1.0")
    lines.append(f"- 鏁版嵁鏉ユ簮: {spec['data_source']}锛坽corpus_dir}锛?)
    lines.append(f"- 鐢ㄩ€? {spec['use_case']}")
    lines.append("")

    lines.append("## 1. 鐢ㄦ埛鐢诲儚鍒ゅ畾")
    lines.append(f"- persona: **{spec['persona']}**锛堟櫘閫氣啋榛樿棰勮鍏ㄨ瑙ｏ紱楂樼骇鈫掓敞鍏ュ弬鏁?鎶€鏈瘖鏂級")
    lines.append(f"- guidance_depth: {intake['guidance_depth']}")
    if spec.get("warnings"):
        lines.append("- 鍙傛暟鏍￠獙鎻愮ず:")
        for w in spec["warnings"]:
            lines.append(f"  - 鈿?{w}")
    lines.append("")

    lines.append("## 2. 寮曟搸閫夋嫨")
    lines.append(f"- 鍚戦噺鍖栧紩鎿? **{engine_used}**锛堥閫?openKylin AI SDK 绔晶锛涙湭瑁呮椂鑷姩闄嶇骇杞婚噺锛?)
    lines.append(f"- 鐢熸垚寮曟搸: **{gen_mode}**锛堥閫?AI SDK 鏂囨湰鐢熸垚锛涙湭瑁呮椂鎶藉彇寮忥級")
    lines.append(f"- 鍚戦噺搴? sqlite3 鏈湴鎸佷箙鍖?)
    lines.append("")

    lines.append("## 3. 绠＄嚎缁熻")
    lines.append(f"- 閲囬泦鏂囨。: {len(docs)} 浠?)
    lines.append(f"- 鍒嗗潡鎬绘暟: {len(chunks)}锛坈hunk_size={params['chunk_size']}, overlap={params['chunk_overlap']}锛?)
    lines.append(f"- 妫€绱㈡潈閲? BM25 {params['bm25_weight']:.0%} + 鍚戦噺 {params['vector_weight']:.0%}锛宼op_k={params['top_k']}")
    lines.append("")

    lines.append("## 4. 妫€绱㈠懡涓殑楂樼浉鍏冲垎鍧?)
    for i, item in enumerate(fused[:params["top_k"]], 1):
        c = item["chunk"]
        lines.append(f"{i}. **{c['heading']}**锛坽c['source']}锛? score={item['score']:.3f} "
                     f"(bm25 {item['bm25']:.2f} / vec {item['vec']:.2f})")
        lines.append(f"   > {c['text'][:90]}{'鈥? if len(c['text']) > 90 else ''}")
    lines.append("")

    lines.append("## 5. 鍥炵瓟")
    lines.append(answer["text"])
    lines.append("")
    if answer["sources"]:
        lines.append("**寮曠敤鏉ユ簮:**")
        for src, hd in answer["sources"]:
            lines.append(f"- {hd} 路 {src}")
    else:
        lines.append("*鏈懡涓紩鐢ㄦ潵婧?")
    lines.append("")

    lines.append("## 6. 璐ㄩ噺涓庤皟浼樺缓璁?)
    hit = sum(1 for item in fused[:params["top_k"]] if item["score"] >= params.get("min_hit_score", 0.02))
    cov = hit / max(params["top_k"], 1)
    lines.append(f"- 鍛戒腑璐ㄩ噺: top-{params['top_k']} 涓湁鏁堝懡涓?{hit}锛岃鐩栫巼绾?{cov:.0%}")
    if spec["persona"] == "ordinary":
        lines.append("- 寤鸿: 鏂囨。瓒婂瓒婂噯锛涜嫢鍥炵瓟涓嶅噯锛屽彲澧炲ぇ chunk_size 鎴栬ˉ鍏呮洿澶氳祫鏂欓噸寤虹储寮曘€?)
    else:
        lines.append("- 杩涢樁璇婃柇: 鍙皟 chunk_size/overlap/top_k/妫€绱㈡潈閲嶉噸璺戯紱"
                     "濡傞渶鏇村己璇箟鍙畨瑁?AI SDK 绔晶妯″瀷鍒囨崲鍘熺敓寮曟搸銆?)
    lines.append("")

    lines.append("---")
    lines.append("鐢?ai-rag-build 鐢熸垚 路 MulanPSL-2.0")
    return "\n".join(lines)


def write_report(intake, engine_used, gen_mode, docs, chunks, fused, answer, params, corpus_dir, out_path):
    md = gen_report(intake, engine_used, gen_mode, docs, chunks, fused, answer, params, corpus_dir)
    import os
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(md)
    return out_path
