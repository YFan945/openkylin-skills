#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
report.py — 生成 Markdown 报告
包含：intake 判定、引擎选择、管线统计、命中分块、知识图谱路径、回答与来源、质量指标、调优建议。
"""
import datetime


def _ts():
    return datetime.datetime.now().strftime("%Y-%m-%d_%H-%M-%S")


def _fusion_line(params):
    """按实际融合方式输出，避免把 RRF 写成固定权重百分比。"""
    if params.get("fusion") == "weighted":
        return (f"检索融合: 加权 BM25 {params['bm25_weight']:.0%} + "
                f"向量 {params['vector_weight']:.0%}，top_k={params['top_k']}")
    return f"检索融合: RRF 排名融合（k={params.get('rrf_k', 60)}），top_k={params['top_k']}"


def gen_report(intake, engine_used, gen_mode, docs, chunks, fused, answer, params,
               corpus_dir, graph_context=None):
    lines = []
    spec = intake["project_spec"]
    lines.append("# openKylin RAG 构建报告")
    lines.append("")
    lines.append(f"- 生成时间: {_ts()}")
    lines.append(f"- 技能: openkylin-rag-builder v0.1.0")
    lines.append(f"- 数据来源: {spec['data_source']}（{corpus_dir}）")
    lines.append(f"- 用途: {spec['use_case']}")
    lines.append("")

    lines.append("## 1. 用户画像判定")
    lines.append(f"- persona: **{spec['persona']}**（普通→默认预设全讲解；高级→注入参数+技术诊断）")
    lines.append(f"- guidance_depth: {intake['guidance_depth']}")
    if spec.get("warnings"):
        lines.append("- 参数校验提示:")
        for w in spec["warnings"]:
            lines.append(f"  - [WARN] {w}")
    lines.append("")

    lines.append("## 2. 引擎选择")
    lines.append(f"- 向量化引擎: **{engine_used}**（首选 openKylin AI SDK 端侧；未装时自动降级轻量）")
    lines.append(f"- 生成引擎: **{gen_mode}**（首选 AI SDK 文本生成；未装时抽取式）")
    lines.append(f"- 向量库: sqlite3 本地持久化")
    lines.append("")

    lines.append("## 3. 管线统计")
    lines.append(f"- 采集文档: {len(docs)} 份")
    lines.append(f"- 分块总数: {len(chunks)}（chunk_size={params['chunk_size']}, overlap={params['chunk_overlap']}）")
    lines.append(f"- {_fusion_line(params)}")
    lines.append("")

    lines.append("## 4. 检索命中的高相关分块")
    for i, item in enumerate(fused[:params["top_k"]], 1):
        c = item["chunk"]
        lines.append(f"{i}. **{c['heading']}**（{c['source']}）  score={item['score']:.3f} "
                     f"(bm25 {item['bm25']:.2f} / vec {item['vec']:.2f})")
        lines.append(f"   > {c['text'][:90]}{'…' if len(c['text']) > 90 else ''}")
    lines.append("")

    if graph_context:
        lines.append("## 5. 知识图谱路径（多跳/实体关系补充）")
        for g in graph_context[:10]:
            lines.append(f"- {g}")
        lines.append("")

    lines.append("## 6. 回答")
    lines.append(answer["text"])
    lines.append("")
    if answer.get("sources"):
        lines.append("**引用来源:**")
        for src, hd in answer["sources"]:
            lines.append(f"- {hd} · {src}")
    else:
        lines.append("*未命中引用来源*")
    lines.append("")

    lines.append("## 7. 质量与调优建议")
    hit = sum(1 for item in fused[:params["top_k"]] if item["score"] >= params.get("min_hit_score", 0.02))
    cov = hit / max(params["top_k"], 1)
    lines.append(f"- 命中质量: top-{params['top_k']} 中有效命中 {hit}，覆盖率约 {cov:.0%}")
    if spec["persona"] == "ordinary":
        lines.append("- 建议: 文档越多越准；若回答不准，可增大 chunk_size 或补充更多资料重建索引。")
    else:
        lines.append("- 进阶诊断: 可调 chunk_size/overlap/top_k/融合方式(rrf|weighted)重跑；"
                     "如需更强语义可安装 AI SDK 端侧模型切换原生引擎。")
    lines.append("")

    lines.append("---")
    lines.append("由 openkylin-rag-builder 生成 · MulanPSL-2.0")
    return "\n".join(lines)


def write_report(intake, engine_used, gen_mode, docs, chunks, fused, answer, params,
                 corpus_dir, out_path, graph_context=None):
    md = gen_report(intake, engine_used, gen_mode, docs, chunks, fused, answer, params,
                    corpus_dir, graph_context)
    import os
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(md)
    return out_path
