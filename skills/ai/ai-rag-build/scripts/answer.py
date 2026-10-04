#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
answer.py — 生成/抽取式回答
- preferred: openKylin AI SDK 文本生成（libkysdk-genai-nlp-dev，端侧/云端/自定义）
- fallback: 抽取式 —— 从命中的高分分块中抽取最相关句子，并附引用来源。
  零模型依赖，openKylin 未装 SDK 时也能给出「有来源可追溯」的答案。
"""
import re


# 句子切分（中文句号/感叹/问号/分号 + 换行）
SENT_SPLIT = re.compile(r"(?<=[。！？；;])\s*|\n+")


def _score_sentence(sent, q_tokens):
    q_tokens = set(q_tokens)
    if not q_tokens:
        return 0.0
    hit = sum(1 for t in q_tokens if t in sent)
    # 奖励长度适中的句子
    len_bonus = 1.0 if 8 <= len(sent) <= 80 else 0.5
    return hit / len(q_tokens) * len_bonus


def extractive_answer(query, fused, max_sents=3):
    from textutil import tokenize
    q_tokens = tokenize(query)
    selected = []
    for item in fused:
        text = item["chunk"]["text"].replace("\n", " ")
        for sent in SENT_SPLIT.split(text):
            sent = sent.strip()
            if len(sent) < 6:
                continue
            sc = _score_sentence(sent, q_tokens)
            if sc > 0:
                selected.append((sc, sent, item["chunk"]["source"], item["chunk"]["heading"]))
    selected.sort(key=lambda x: x[0], reverse=True)
    top = selected[:max_sents]
    if not top:
        return {"text": "未在知识库中检索到与问题直接相关的内容。建议补充更多相关文档后重新建索引。",
                "sources": [], "mode": "extractive", "covered": False}
    body = "\n".join(s for _, s, _, _ in top)
    sources = []
    for _, _, src, hd in top:
        if src not in [s[0] for s in sources]:
            sources.append((src, hd))
    return {"text": body, "sources": sources, "mode": "extractive", "covered": True}


class AISDKGenerator:
    """openKylin AI SDK 文本生成（路线①，需 AI 子系统 + 已配置生成模型）。
    未安装/未就绪时 available=False。真实取数依赖 AI 子系统 runtime，按头文件实现。"""
    NAME = "openkylin-aisdk"

    def __init__(self):
        import ctypes
        self._lib = None
        try:
            self._lib = ctypes.CDLL("libkysdk-genai-nlp.so")
            self._lib.text_generate_create_session.restype = ctypes.c_void_p
            self._session = self._lib.text_generate_create_session()
            if not self._session:
                raise RuntimeError("create session 返回空")
        except Exception as e:  # noqa
            self._lib = None
            self._err = str(e)

    @property
    def available(self):
        # answer() 尚未实现（见下），即使 .so 已加载也不视为可用，
        # 否则 build_answerer 会优先返回本引擎、遮蔽可用的 Gateway/抽取式。
        # 待 AI 子系统 runtime 取数落地后，把 _answer_implemented 置 True 即可。
        return self._lib is not None and getattr(self, "_answer_implemented", False)

    def answer(self, question, context):
        raise NotImplementedError("AISDK 文本生成取数需 AI 子系统 runtime 就绪；Demo 以抽取式/网关兜底")


class OpenKylinGatewayGenerator:
    """openKylin LLM Gateway（https://llm-gateway.openkylin.top，OpenAI 兼容）。
    官方免费 token 渠道领取 API Key 后在 config 配置即可启用真生成式问答；
    未配置 key / 请求失败时 available=False 或 answer() 抛异常，由调用方回退抽取式。
    仅用 stdlib urllib，零第三方依赖。"""
    NAME = "openkylin-gateway"

    def __init__(self, url, model, api_key, timeout=40):
        self.url = url
        self.model = model
        self.api_key = (api_key or "").strip()
        self.timeout = timeout
        self._err = ""
        if not self.api_key or self.api_key.lower().startswith("<") or "your" in self.api_key.lower():
            self._err = "未配置有效 openKylin LLM Gateway API Key"

    @property
    def available(self):
        return bool(self.api_key) and not self._err

    def answer(self, question, context):
        import json
        import urllib.request

        # context: 检索命中的 top chunks，每项 dict 含 source/heading/text
        prompt = (
            "你是 openKylin 上的本地知识库问答助手。请严格依据下面提供的资料回答问题；"
            "资料不足时明确说'资料中未找到相关内容'，不要编造。\n\n"
            "=== 资料 ==="
        )
        body = "\n\n".join("- " + (c.get("text") or "").replace("\n", " ") for c in context if c)
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": prompt},
                {"role": "user", "content": f"资料：\n{body}\n\n问题：{question}"},
            ],
            "temperature": 0.2,
            "max_tokens": 800,
        }
        req = urllib.request.Request(
            self.url,
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Authorization": "Bearer " + self.api_key,
            },
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=self.timeout) as resp:
            data = json.loads(resp.read().decode("utf-8", "replace"))
        text = (data.get("choices") or [{}])[0].get("message", {}).get("content", "").strip()
        sources = [(c.get("source", ""), c.get("heading", "")) for c in context if c]
        return {"text": text or "（网关未返回内容）", "mode": self.NAME,
                "covered": bool(text), "sources": sources}


def build_answerer(cfg, prefer_native=True):
    """回答引擎选择：AI SDK 原生 > openKylin LLM Gateway > 抽取式。
    任一优先项不可用即逐级回退，保证零模型依赖也能回答。"""
    gen_cfg = cfg.get("engines", {}).get("generation", {})

    if prefer_native:
        sdk = AISDKGenerator()
        if sdk.available:
            return sdk, sdk.NAME

    gw = gen_cfg.get("openkylin-gateway", {})
    if gw:
        gateway = OpenKylinGatewayGenerator(
            gw.get("url", "https://llm-gateway.openkylin.top/v1/chat/completions"),
            gw.get("model", "deepseek-v4-flash"),
            gw.get("api_key", ""),
        )
        if gateway.available:
            return gateway, gateway.NAME

    return None, "extractive"
