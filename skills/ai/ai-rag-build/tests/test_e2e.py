#!/usr/bin/env python3
"""test_e2e.py — 端到端集成测试：三技能联动

1. ai-rag-build 建库
2. ai-rag-optimize 诊断
3. ai-vector-db 选型+基准
"""
import unittest, sys, os, sqlite3, tempfile, subprocess, json

HERE = os.path.dirname(os.path.abspath(__file__))
BUILD = os.path.normpath(os.path.join(HERE, "..", "..", "ai-rag-build"))
OPT = os.path.normpath(os.path.join(HERE, "..", "..", "ai-rag-optimize"))
VDB = os.path.normpath(os.path.join(HERE, "..", "..", "ai-vector-db"))
SAMPLES = os.path.join(BUILD, "samples")


def _run(cmd, timeout):
    """子进程统一 UTF-8 双向，避免 Windows GBK 控制台导致解码/编码崩溃。"""
    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    return subprocess.run(cmd, capture_output=True, text=True,
                          encoding="utf-8", errors="replace",
                          timeout=timeout, env=env)


class TestE2EPipeline(unittest.TestCase):
    """完整管线：建库→诊断→选型"""
    shared_tmp = None

    @classmethod
    def setUpClass(cls):
        cls.shared_tmp = tempfile.mkdtemp()

    def setUp(self):
        self.tmp = self.shared_tmp

    def test_01_build_rag(self):
        """ai-rag-build: 从samples建库并问答"""
        out = os.path.join(self.tmp, "report")
        os.makedirs(out, exist_ok=True)
        r = _run(
            [sys.executable, os.path.join(BUILD, "scripts", "main.py"),
             "--mode", "full", "--data", SAMPLES,
             "--query", "RAG是什么", "--out", out],
            timeout=30
        )
        self.assertEqual(r.returncode, 0, f"stderr: {r.stderr[-500:]}")
        self.assertIn("完成", r.stdout)
        self.assertIn("39", r.stdout)  # 39 chunks
        # 报告生成
        reports = os.listdir(out)
        self.assertTrue(any(f.endswith(".md") for f in reports))
        # 索引生成
        self.assertTrue(os.path.exists(os.path.join(out, "rag_index.db")))

    def test_02_diagnose(self):
        """ai-rag-optimize: 诊断刚建的库"""
        db = os.path.join(self.tmp, "report", "rag_index.db")
        if not os.path.exists(db):
            self.skipTest("需要先跑test_01")
        r = _run(
            [sys.executable, os.path.join(OPT, "scripts", "diagnose.py"),
             "--db", db, "--query", "RAG"],
            timeout=15
        )
        self.assertEqual(r.returncode, 0, f"stderr: {r.stderr[-300:]}")
        self.assertIn("分块", r.stdout)

    def test_03_optimize_advice(self):
        """ai-rag-optimize: 获取优化建议"""
        r = _run(
            [sys.executable, os.path.join(OPT, "scripts", "optimize.py"),
             "--symptom", "幻觉"],
            timeout=10
        )
        self.assertEqual(r.returncode, 0)
        self.assertIn("temperature", r.stdout)

    def test_04_choose_vector_db(self):
        """ai-vector-db: 选型"""
        r = _run(
            [sys.executable, os.path.join(VDB, "scripts", "choose.py"),
             "--chunks", "50000", "--arch", "x86_64"],
            timeout=10
        )
        self.assertEqual(r.returncode, 0)
        self.assertIn("sqlite3", r.stdout)

    def test_05_benchmark(self):
        """ai-vector-db: 基准"""
        db = os.path.join(self.tmp, "report", "rag_index.db")
        if not os.path.exists(db):
            self.skipTest("需要先跑test_01")
        r = _run(
            [sys.executable, os.path.join(VDB, "scripts", "benchmark.py"),
             "--db", db],
            timeout=15
        )
        self.assertEqual(r.returncode, 0)
        self.assertIn("chunks", r.stdout)


if __name__ == "__main__":
    unittest.main()
