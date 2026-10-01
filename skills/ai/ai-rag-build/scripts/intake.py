#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
intake.py — 双人格自适应入口
根据用户的一句话描述（「数据是什么」+「用来干什么」），判定 persona（普通/高级），
产出结构化 project_spec 与引导深度 guidance_depth。

普通用户: 只给自然语言 → 走默认预设(presets)，全程讲解「为什么这么设」。
高级用户: 描述含技术参数(chunk/embedding/向量库/检索/模型/部署) → 解析注入参数、
          校验合法性、跳过基础讲解、给技术级诊断。
"""
import json
import os
import re
import sys


def load_config():
    cfg_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "config.json")
    if not os.path.exists(cfg_path):
        # 允许技能根目录放 config.json 的场景
        alt = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "config.json")
        cfg_path = alt if os.path.exists(alt) else cfg_path
    with open(cfg_path, "r", encoding="utf-8") as f:
        return json.load(f)


# ---------- 参数解析（高级用户注入） ----------
_NUM = r"-?\d+(?:\.\d+)?"
_PATTERNS = {
    "chunk_size": re.compile(r"chunk[_ ]?size[:：=\s]*(" + _NUM + r")", re.I),
    "chunk_overlap": re.compile(r"overlap[:：=\s]*(" + _NUM + r")", re.I),
    "max_chars": re.compile(r"(?:max_)?chars?(?:[\u4e00-\u9fa5]*)(?:[:：=\s]*)(" + _NUM + r")", re.I),
    "top_k": re.compile(r"top[-_ ]?k[:：=\s]*(" + _NUM + r")", re.I),
    "bm25_weight": re.compile(r"bm25[_ ]?weight[:：=\s]*(" + _NUM + r")", re.I),
    "vector_weight": re.compile(r"vector[_ ]?weight[:：=\s]*(" + _NUM + r")", re.I),
}


def parse_advanced_params(text, presets):
    """从高级用户描述中抽取可注入的参数，校验后合并进 presets。"""
    params = {}
    for key, pat in _PATTERNS.items():
        m = pat.search(text)
        if m:
            params[key] = float(m.group(1)) if key in ("bm25_weight", "vector_weight") else int(float(m.group(1)))
    # 统一 key：与 run_intake / config.presets 对齐
    if "top_k" in params:
        params["retrieval_top_k"] = params.pop("top_k")
    if "max_chars" in params:
        params["max_chars_per_chunk"] = params.pop("max_chars")
    # 归一化权重
    if "bm25_weight" in params or "vector_weight" in params:
        b = params.get("bm25_weight", presets.get("bm25_weight", 0.4))
        v = params.get("vector_weight", presets.get("vector_weight", 0.6))
        total = b + v
        params["bm25_weight"] = b / total
        params["vector_weight"] = v / total
    # 合法性校验
    warns = []
    if params.get("chunk_size", 1) < 16:
        warns.append("chunk_size 过小(建议>=16)，检索会碎片化")
    if params.get("chunk_size", 512) > 4000:
        warns.append("chunk_size 过大(建议<=4000)，会稀释语义")
    overlap = params.get("chunk_overlap", 0)
    if overlap and overlap >= params.get("chunk_size", 512):
        warns.append("overlap 不应 >= chunk_size")
    if params.get("retrieval_top_k", 5) > 30:
        warns.append("top_k 过大(建议<=30)，降低答案精度")
    return params, warns


def classify_persona(text, cfg):
    adv = cfg["intake"]["persona_keywords"]["advanced"]
    score = sum(1 for k in adv if k.lower() in text.lower())
    return "advanced" if score >= 2 else "ordinary"


def guess_data_source_and_use(text):
    """从口语描述中粗提取 数据来源 与 用途。"""
    ds, uc = text.strip(), text.strip()
    # 常见来源提示
    for src in ["文档", "文档", "手册", "官网", "gitee", "仓库", "issue", "日志", "csv", "excel", "数据库"]:
        if src.lower() in text.lower():
            ds = src
            break
    # 用途提示
    for use in ["问答", "助手", "回答", "客服", "检索", "搜索", "总结", "报告"]:
        if use in text:
            uc = use
            break
    return ds, uc


def run_intake(user_input, cfg=None):
    cfg = cfg or load_config()
    presets = dict(cfg["presets"])
    persona = classify_persona(user_input, cfg)

    params, warns = {}, []
    if persona == "advanced":
        params, warns = parse_advanced_params(user_input, presets)
    merged = dict(presets)
    merged.update(params)

    data_source, use_case = guess_data_source_and_use(user_input)

    project_spec = {
        "data_source": data_source,
        "use_case": use_case,
        "persona": persona,
        "params": {
            "chunk_size": merged["chunk_size"],
            "chunk_overlap": merged["chunk_overlap"],
            "max_chars_per_chunk": merged["max_chars_per_chunk"],
            "top_k": merged["retrieval_top_k"],
            "bm25_weight": merged["bm25_weight"],
            "vector_weight": merged["vector_weight"],
        },
        "deployment": "本地/端侧优先（openKylin AI SDK），无模型时自动降级轻量",
        "warnings": warns,
    }
    return {
        "project_spec": project_spec,
        "guidance_depth": cfg["intake"]["guidance_depth"][persona],
        "persona": persona,
    }


if __name__ == "__main__":
    q = sys.argv[1] if len(sys.argv) > 1 else "我有一堆 openKylin 文档，想做个助手回答配置问题"
    r = run_intake(q)
    print(json.dumps(r, ensure_ascii=False, indent=2))
