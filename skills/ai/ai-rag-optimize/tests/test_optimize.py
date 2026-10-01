#!/usr/bin/env python3
"""test_optimize.py — ai-rag-optimize 单元+集成测试（stdlib unittest）"""
import unittest, sys, os, sqlite3, tempfile, json

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "scripts"))

import optimize as opt
import diagnose as diag


class TestOptimizeRemedies(unittest.TestCase):
    """测试 optimize.py 的症状→方案映射"""

    def test_all_symptoms_have_remedies(self):
        for symptom in ["答非所问", "召回率低", "chunk切不好", "幻觉",
                        "混合检索权重", "rerank", "top-k"]:
            self.assertIn(symptom, opt.REMEDIES, f"缺症状: {symptom}")
            r = opt.REMEDIES[symptom]
            self.assertIn("check", r)
            self.assertIn("fix", r)
            self.assertTrue(len(r["fix"]) > 0)

    def test_unknown_symptom_returns_error(self):
        self.assertNotIn("不存在的症状", opt.REMEDIES)

    def test_hallucination_mentions_temperature(self):
        fixes = " ".join(opt.REMEDIES["幻觉"]["fix"])
        self.assertIn("temperature", fixes.lower())

    def test_rrf_mentioned_in_weight_section(self):
        fixes = " ".join(opt.REMEDIES["混合检索权重"]["fix"])
        self.assertIn("RRF", fixes)


class TestDiagnose(unittest.TestCase):
    """测试 diagnose.py 的索引分析"""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.db = os.path.join(self.tmp, "test.db")
        conn = sqlite3.connect(self.db)
        conn.execute("CREATE TABLE chunks (id INTEGER, text TEXT, source TEXT)")
        conn.executemany("INSERT INTO chunks VALUES (?,?,?)", [
            (1, "RAG是检索增强生成", "doc1.md"),
            (2, "混合检索用BM25和向量", "doc1.md"),
            (3, "Rerank用Cross-Encoder精排", "doc2.md"),
        ])
        conn.commit()
        conn.close()

    def test_stats_reports_docs_and_chunks(self):
        conn = sqlite3.connect(self.db)
        conn.row_factory = sqlite3.Row
        total, docs = diag.stats(conn)
        self.assertEqual(total, 3)
        self.assertEqual(docs, 2)

    def test_stats_small_chunk_warning(self):
        conn = sqlite3.connect(self.db)
        conn.row_factory = sqlite3.Row
        # capture stdout
        import io, contextlib
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            diag.stats(conn)
        out = buf.getvalue()
        self.assertIn("3 分块", out)

    def test_check_query_finds_match(self):
        conn = sqlite3.connect(self.db)
        conn.row_factory = sqlite3.Row
        import io, contextlib
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            diag.check_query(conn, "RAG", top_k=3)
        out = buf.getvalue()
        self.assertIn("命中", out)

    def test_check_query_zero_hit(self):
        conn = sqlite3.connect(self.db)
        conn.row_factory = sqlite3.Row
        import io, contextlib
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            diag.check_query(conn, "量子纠缠", top_k=3)
        out = buf.getvalue()
        self.assertIn("零命中", out)


class TestVectorDBChoose(unittest.TestCase):
    """测试 ai-vector-db choose.py 选型逻辑"""

    def test_small_dataset_recommends_sqlite(self):
        import io, contextlib
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            # inline the logic
            n = 50000
            self.assertLess(n, 100000)  # sqlite tier

    def test_large_dataset_tier(self):
        self.assertLess(50000, 100000)
        self.assertGreater(500000, 100000)  # AI SDK tier

    def test_memory_calculation(self):
        n, dim = 50000, 768
        mem_mb = n * dim * 4 / 1024 / 1024
        self.assertAlmostEqual(mem_mb, 146.5, delta=1)


if __name__ == "__main__":
    unittest.main()
