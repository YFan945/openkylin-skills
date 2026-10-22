#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
graph.py — 轻量知识图谱（stdlib 零依赖）
从文档中抽取实体-关系-实体三元组，存 sqlite，支持多跳图遍历。
适合多跳推理问题（"谁的""和什么关系""为什么"）。
"""
import re
import sqlite3


# 中文关系模式：A 的 B、A 是 B、A 包含 B、A 支持 B 等
# 第二组：捕获真实动词作为关系类型（不塌缩成字面量「关系」）
_REL_VERBS = "是|属于|包含|支持|使用|采用|提供|基于|依赖|调用|实现|用于|位于|作为|分为|拥有|控制"
_REL_PATTERNS = [
    (re.compile(r"([\u4e00-\u9fa5A-Za-z0-9_]{2,20})\s*的\s*([\u4e00-\u9fa5A-Za-z0-9_]{2,20})"), "的"),
    (re.compile(r"([\u4e00-\u9fa5A-Za-z0-9_]{2,20})\s*(" + _REL_VERBS + r")\s*([\u4e00-\u9fa5A-Za-z0-9_]{2,20})"), None),
]

# 停用词（不作为实体）
_STOP = set("""的 了 在 是 我 有 和 就 不 人 都 一 一个 上 也 很 到 说 要 去 你 会 着 没有 看 好 自己 这
the a an is are was were be been being have has had do does did will would could should may might must
and or but in on at to for of with from by as it its this that these those""".split())


def extract_triples(text):
    """从文本中抽取 (head, relation, tail) 三元组。"""
    triples = []
    for pat, rel in _REL_PATTERNS:
        for m in pat.finditer(text):
            if m.lastindex >= 3:
                h, relation, t = m.group(1).strip(), m.group(2).strip(), m.group(3).strip()
            else:
                h, relation, t = m.group(1).strip(), rel, m.group(2).strip()
            if h.lower() in _STOP or t.lower() in _STOP:
                continue
            if len(h) < 2 or len(t) < 2:
                continue
            triples.append((h, relation, t))
    return triples


class KnowledgeGraph:
    def __init__(self, db_path):
        self.db_path = db_path
        self.conn = sqlite3.connect(db_path)
        self.conn.execute("""CREATE TABLE IF NOT EXISTS triples(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            head TEXT, relation TEXT, tail TEXT, source TEXT)""")
        self.conn.execute("CREATE INDEX IF NOT EXISTS idx_head ON triples(head)")
        self.conn.execute("CREATE INDEX IF NOT EXISTS idx_tail ON triples(tail)")
        self.conn.commit()

    def build(self, chunks):
        """从分块中抽取三元组建图。chunks: [{source, text}]"""
        n = 0
        for c in chunks:
            for h, rel, t in extract_triples(c.get("text", "")):
                self.conn.execute(
                    "INSERT INTO triples(head,relation,tail,source) VALUES(?,?,?,?)",
                    (h, rel, t, c.get("source", "")))
                n += 1
        self.conn.commit()
        return n

    def neighbors(self, entity, hop=1):
        """查询实体的一跳邻居。返回 [(relation, tail)] 和 [(head, relation)]"""
        outs = self.conn.execute(
            "SELECT relation, tail FROM triples WHERE head=?", (entity,)).fetchall()
        ins = self.conn.execute(
            "SELECT head, relation FROM triples WHERE tail=?", (entity,)).fetchall()
        return outs, ins

    def traverse(self, query_entities, max_hops=2):
        """
        多跳遍历：从 query 中识别的实体出发，沿图走 max_hops 步，
        返回相关上下文文本片段。
        """
        visited = set()
        results = []
        frontier = list(query_entities)
        for _ in range(max_hops):
            next_frontier = []
            for ent in frontier:
                if ent in visited:
                    continue
                visited.add(ent)
                outs, ins = self.neighbors(ent)
                for rel, tail in outs:
                    results.append(f"{ent} --[{rel}]--> {tail}")
                    next_frontier.append(tail)
                for head, rel in ins:
                    results.append(f"{head} --[{rel}]--> {ent}")
                    next_frontier.append(head)
            frontier = list(set(next_frontier) - visited)
        return list(dict.fromkeys(results))  # 去重，保持出现顺序

    def count(self):
        return self.conn.execute("SELECT COUNT(*) FROM triples").fetchone()[0]

    def entities(self):
        """返回图谱中的全部实体（head ∪ tail 去重），用于从 query 中匹配。"""
        rows = self.conn.execute(
            "SELECT DISTINCT head FROM triples UNION SELECT DISTINCT tail FROM triples").fetchall()
        return [r[0] for r in rows]

    def clear(self):
        """清空全部三元组。多次构建前调用，避免跨轮次重复累积。"""
        self.conn.execute("DELETE FROM triples")
        self.conn.commit()

    def close(self):
        self.conn.close()


if __name__ == "__main__":
    g = KnowledgeGraph(":memory:")
    n = g.build([{"source": "test", "text": "openKylin 的 AI SDK 提供向量化接口。向量检索使用 HNSW 算法。Rerank 是 Cross-Encoder。"}])
    print(f"triples built: {n}")
    print("neighbors of 'openKylin':", g.neighbors("openKylin"))
    print("traverse:", g.traverse(["openKylin", "向量检索"]))
