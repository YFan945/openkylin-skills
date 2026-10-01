#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
textutil.py — 轻量中文/混合文本分词（零依赖）
用于 BM25 词频与轻量 hashing 向量。不引入 jieba，保证 openKylin 零安装可跑。
规则：
- 连续 CJK 字符 → 产出 1-gram 与 2-gram token
- 连续拉丁字母/数字 → 整段按小写作为一个 token（再按分隔符拆分）
- 停用标点
"""
import re

CJK = re.compile(r"[\u4e00-\u9fff]+")
LATIN = re.compile(r"[a-z0-9][a-z0-9]+", re.I)
SEP = re.compile(r"[a-z0-9]+", re.I)

STOPWORDS = set("的是了和与或一个中为在及把被从对于通过用来使用可以需要这个那个这些那些我们你们他们我你他她它就都而但且若则所之乎者也")


def _cjk_tokens(run):
    n = len(run)
    toks = set()
    for i in range(n):
        ch = run[i]
        if ch in STOPWORDS:
            continue  # 单字停用词直接跳过
        toks.add(ch)          # unigram
        if i + 1 < n:
            toks.add(run[i:i + 2])  # bigram
    return toks


def tokenize(text):
    toks = set()
    for m in CJK.finditer(text):
        toks |= _cjk_tokens(m.group(0))
    for m in SEP.finditer(text):
        w = m.group(0).lower()
        if len(w) >= 2 and w not in STOPWORDS:
            toks.add(w)
    return list(toks)


def ngram_hash(token, dim):
    """把 token 散列到 [0, dim)。"""
    h = 2166136261
    for ch in token.encode("utf-8"):
        h ^= ch
        h = (h * 16777619) & 0xFFFFFFFF
    return h % dim


if __name__ == "__main__":
    print(tokenize("openKylin 文档智能分块与向量化，检索问答"))
