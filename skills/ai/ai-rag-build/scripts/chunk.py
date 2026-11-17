#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
chunk.py — 智能分块
按「标题-正文」结构切分 + 大小上限与重叠，避免跨主题碎片。
对无标题的纯文本退化为按字符滑动切分。
"""
import re

HEADING = re.compile(r"^\s*(#{1,6})\s+(.+?)\s*$")


def split_by_headings(text):
    """把文档按 markdown 标题层级切成分段 [(level, title, body)]。"""
    lines = text.splitlines()
    sections, cur_level, cur_title, cur_body = [], 0, None, []
    for ln in lines:
        m = HEADING.match(ln)
        if m:
            if cur_title is not None:
                sections.append((cur_level, cur_title, "\n".join(cur_body)))
            cur_level, cur_title, cur_body = len(m.group(1)), m.group(2).strip(), []
        else:
            if cur_title is None:
                # 标题前的导言归入根部
                if not cur_body:
                    cur_level, cur_title, cur_body = 0, "前言", []
                cur_body.append(ln)
            else:
                cur_body.append(ln)
    if cur_title is not None:
        sections.append((cur_level, cur_title, "\n".join(cur_body)))
    return sections


def split_plain(text, size, overlap):
    """纯文本按字符滑动切分。"""
    chunks, i, n = [], 0, len(text)
    while i < n:
        end = min(i + size, n)
        chunks.append(text[i:end])
        if end >= n:
            break
        i = max(i + size - overlap, i + 1)
    return chunks


def chunk_docs(docs, chunk_size=512, overlap=64, max_chars_per_chunk=800):
    """返回 [{source, heading, seq, text}]"""
    out, seq = [], 0
    for doc in docs:
        text = doc["text"].strip()
        if not text:
            continue
        sections = split_by_headings(text)
        has_heading = any(lvl > 0 for lvl, _, _ in sections)
        if has_heading:
            for lvl, heading, body in sections:
                body = body.strip()
                if not body:
                    continue
                if len(body) <= max_chars_per_chunk:
                    seq += 1
                    out.append({"source": doc["path"], "heading": heading, "seq": seq, "text": body})
                else:
                    for piece in split_plain(body, chunk_size, overlap):
                        seq += 1
                        out.append({"source": doc["path"], "heading": heading, "seq": seq, "text": piece})
        else:
            for piece in split_plain(text, chunk_size, overlap):
                seq += 1
                out.append({"source": doc["path"], "heading": "全文", "seq": seq, "text": piece})
    return out


if __name__ == "__main__":
    import json
    import sys
    from collect import collect
    docs = collect(sys.argv[1:])
    chunks = chunk_docs(docs)
    print(f"{len(docs)} 份文档 -> {len(chunks)} 个分块")
    for c in chunks[:5]:
        print(f"  [{c['seq']}] {c['heading']} | {c['source']} | {len(c['text'])}字")
