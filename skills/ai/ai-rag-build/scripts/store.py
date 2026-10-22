#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
store.py — 本地向量库（sqlite3，零依赖持久化）
存：分块文本 + 元数据 + 向量(BLOB float32)。检索时全量载入做 BM25+向量融合打分，
数据量小时足够；数据量大时可换 FAISS/Chroma（高级用户路线）。
"""
import os
import sqlite3
import struct


def _pack(vec):
    return b"".join(struct.pack("<f", float(x)) for x in vec)


def _unpack(blob):
    n = len(blob) // 4
    return list(struct.unpack("<%df" % n, blob))


class Store:
    def __init__(self, db_path):
        self.db_path = db_path
        self.conn = sqlite3.connect(db_path)
        self.conn.execute("PRAGMA journal_mode=WAL")
        self._init()

    def _init(self):
        self.conn.execute("""CREATE TABLE IF NOT EXISTS chunks(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            source TEXT, heading TEXT, seq INTEGER, text TEXT, vector BLOB)""")
        self.conn.commit()

    def clear(self):
        self.conn.execute("DELETE FROM chunks")
        self.conn.commit()

    def add_chunks(self, chunks, embed_fn):
        """chunks: [{source, heading, seq, text}]；embed_fn(text)->vec"""
        for c in chunks:
            vec = embed_fn(c["text"])
            self.conn.execute(
                "INSERT INTO chunks(source,heading,seq,text,vector) VALUES(?,?,?,?,?)",
                (c["source"], c["heading"], c["seq"], c["text"], _pack(vec)))
        self.conn.commit()

    def all_chunks(self):
        rows = self.conn.execute(
            "SELECT id,source,heading,seq,text,vector FROM chunks").fetchall()
        return [{"id": r[0], "source": r[1], "heading": r[2], "seq": r[3],
                 "text": r[4], "vector": _unpack(r[5])} for r in rows]

    def count(self):
        return self.conn.execute("SELECT COUNT(*) FROM chunks").fetchone()[0]

    def close(self):
        self.conn.close()


if __name__ == "__main__":
    s = Store(":memory:")
    print("store ok, count =", s.count())
