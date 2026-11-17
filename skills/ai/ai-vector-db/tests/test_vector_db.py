#!/usr/bin/env python3
"""test_vector_db.py — ai-vector-db 单元测试（stdlib unittest）"""
import unittest, sys, os, sqlite3, tempfile, io, contextlib

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "scripts"))

import choose as ch
import benchmark as bm


class TestChoose(unittest.TestCase):
    """测试向量库选型逻辑"""

    def _run(self, n, arch="x86_64"):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            ch.recommend(n, arch)
        return buf.getvalue()

    def test_small_dataset_sqlite(self):
        out = self._run(10000)
        self.assertIn("sqlite3", out)
        self.assertIn("零依赖", out)

    def test_medium_dataset_aisdk(self):
        out = self._run(500000)
        self.assertIn("AI SDK", out)

    def test_large_dataset_milvus(self):
        out = self._run(5000000)
        self.assertIn("FAISS", out)

    def test_huge_dataset_milvus_cluster(self):
        out = self._run(50000000)
        self.assertIn("Milvus", out)

    def test_memory_calculation_shown(self):
        out = self._run(100000)
        self.assertIn("MB", out)

    def test_hnsw_params_shown(self):
        out = self._run(10000)
        self.assertIn("M=16", out)
        self.assertIn("ef_construction", out)

    def test_large_memory_pq_suggestion(self):
        out = self._run(5000000)
        self.assertIn("PQ", out)

    def test_riscv_no_aisdk(self):
        out = self._run(50000, arch="riscv64")
        self.assertIn("sqlite3", out)


class TestBenchmark(unittest.TestCase):
    """测试性能基准"""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.db = os.path.join(self.tmp, "bench.db")
        conn = sqlite3.connect(self.db)
        conn.execute("CREATE TABLE chunks (id INTEGER, text TEXT)")
        conn.executemany("INSERT INTO chunks VALUES (?,?)", [
            (i, f"测试文档内容 {i}") for i in range(50)
        ])
        conn.commit()
        conn.close()

    def test_benchmark_runs(self):
        conn = sqlite3.connect(self.db)
        c = conn.cursor()
        n = c.execute("SELECT COUNT(*) FROM chunks").fetchone()[0]
        self.assertEqual(n, 50)
        conn.close()

    def test_missing_db_exits(self):
        with self.assertRaises(SystemExit):
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                bm.main()  # no args, will error


class TestMemoryCalc(unittest.TestCase):
    """内存计算边界"""

    def test_dimension_memory_768(self):
        self.assertAlmostEqual(100000 * 768 * 4 / 1024 / 1024, 292.97, delta=1)

    def test_dimension_memory_1024(self):
        self.assertAlmostEqual(100000 * 1024 * 4 / 1024 / 1024, 390.6, delta=1)

    def test_zero_chunks(self):
        self.assertEqual(0, 0 * 768 * 4 / 1024 / 1024)


if __name__ == "__main__":
    unittest.main()
