#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
test_rag.py — openkylin-rag-builder 单元测试（stdlib unittest，零依赖）
覆盖：textutil / chunk / store 往返 / retrieve 双路融合 / intake 双人格与参数注入 /
      embedder 降级链 / answer 抽取式与引擎选择 / report 生成。
运行：python3 -m unittest tests.test_rag -v
"""
import os
import sys
import unittest
import tempfile
import json

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)          # skills/ai/openkylin-rag-builder/
SCRIPTS = os.path.join(ROOT, "scripts")
sys.path.insert(0, SCRIPTS)


def load_cfg():
    with open(os.path.join(ROOT, "config.json"), "r", encoding="utf-8") as f:
        return json.load(f)


# ---------- textutil ----------
class TestTextUtil(unittest.TestCase):
    def test_cjk_bigram(self):
        from textutil import tokenize
        toks = tokenize("磁盘")
        self.assertIn("磁", toks)
        self.assertIn("盘", toks)
        self.assertIn("磁盘", toks)

    def test_latin_lowercase(self):
        from textutil import tokenize
        toks = tokenize("openKylin")
        self.assertIn("openkylin", toks)

    def test_stopwords_dropped(self):
        from textutil import tokenize
        toks = tokenize("的")
        self.assertEqual([t for t in toks if t == "的"], [])

    def test_ngram_hash_deterministic_in_range(self):
        from textutil import ngram_hash
        for _ in range(50):
            h1 = ngram_hash("openkylin", 256)
            h2 = ngram_hash("openkylin", 256)
            self.assertEqual(h1, h2)
            self.assertTrue(0 <= h1 < 256)

    def test_ngram_hash_spread(self):
        from textutil import ngram_hash
        seen = {ngram_hash("token%d" % i, 256) for i in range(100)}
        self.assertGreater(len(seen), 80)  # 散列分散，不应大量碰撞


# ---------- chunk ----------
class TestChunk(unittest.TestCase):
    def test_split_by_headings(self):
        from chunk import split_by_headings
        text = "# 标题一\n正文一\n## 子标题\n正文二\n纯文本段"
        secs = split_by_headings(text)
        titles = [t for _, t, _ in secs]
        self.assertIn("标题一", titles)
        self.assertIn("子标题", titles)

    def test_chunk_by_heading_small(self):
        from chunk import chunk_docs
        docs = [{"path": "/a.md", "text": "# 磁盘\ndf -h 查看磁盘\n# 内存\nfree -m 查看内存"}]
        chunks = chunk_docs(docs, chunk_size=512, overlap=64, max_chars_per_chunk=800)
        headings = [c["heading"] for c in chunks]
        self.assertIn("磁盘", headings)
        self.assertIn("内存", headings)
        self.assertTrue(all(c["seq"] > 0 for c in chunks))

    def test_long_section_subsplit(self):
        from chunk import chunk_docs
        long_body = "字" * 1200
        docs = [{"path": "/b.md", "text": "# 大节\n" + long_body}]
        chunks = chunk_docs(docs, chunk_size=512, overlap=64, max_chars_per_chunk=800)
        self.assertGreaterEqual(len(chunks), 2)
        # 每个分块不超过 max_chars_per_chunk
        for c in chunks:
            self.assertLessEqual(len(c["text"]), 800)

    def test_plain_text_no_heading(self):
        from chunk import chunk_docs
        docs = [{"path": "/c.txt", "text": "纯文本无标题 " * 100}]
        chunks = chunk_docs(docs, chunk_size=200, overlap=20, max_chars_per_chunk=800)
        self.assertGreater(len(chunks), 1)
        self.assertTrue(all(c["heading"] == "全文" for c in chunks))

    def test_empty_doc_skipped(self):
        from chunk import chunk_docs
        chunks = chunk_docs([{"path": "/x.md", "text": ""}])
        self.assertEqual(chunks, [])


# ---------- store ----------
class TestStore(unittest.TestCase):
    def test_roundtrip(self):
        from store import Store, _pack, _unpack
        vec = [0.1, -0.2, 0.3, 0.4]
        back = _unpack(_pack(vec))
        self.assertEqual(len(back), 4)
        for a, b in zip(vec, back):
            self.assertAlmostEqual(a, b, places=5)

    def test_add_and_query(self):
        from store import Store
        with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
            dbp = f.name
        try:
            s = Store(dbp)
            s.clear()
            s.add_chunks([
                {"source": "/a.md", "heading": "H1", "seq": 1, "text": "df -h 查看磁盘"},
                {"source": "/a.md", "heading": "H2", "seq": 2, "text": "free -m 查看内存"},
            ], embed_fn=lambda t: [1.0, 0.0])
            self.assertEqual(s.count(), 2)
            allc = s.all_chunks()
            self.assertEqual(len(allc), 2)
            self.assertEqual(allc[0]["vector"], [1.0, 0.0])
            s.close()
        finally:
            os.unlink(dbp)


# ---------- retrieve ----------
class TestRetrieve(unittest.TestCase):
    def _chunks(self):
        return [
            {"id": 1, "source": "/a", "heading": "磁盘", "seq": 1,
             "text": "df -h 查看磁盘空间", "vector": [1.0, 0.0]},
            {"id": 2, "source": "/a", "heading": "内存", "seq": 2,
             "text": "free -m 查看内存占用", "vector": [0.0, 1.0]},
            {"id": 3, "source": "/a", "heading": "其他", "seq": 3,
             "text": "今天天气很好适合出门散步", "vector": [0.5, 0.5]},
        ]

    def test_disk_query_ranks_disk_first(self):
        from retrieve import retrieve, top_k
        chunks = self._chunks()
        fused = retrieve(chunks, [1.0, 0.0], "如何检查磁盘空间",
                         {"bm25_weight": 0.4, "vector_weight": 0.6, "min_hit_score": 0.02},
                         embed_fn=None)
        top = top_k(fused, 3)
        self.assertEqual(top[0]["chunk"]["heading"], "磁盘")
        self.assertGreater(top[0]["score"], top[-1]["score"])

    def test_empty_chunks(self):
        from retrieve import retrieve
        self.assertEqual(retrieve([], [1, 0], "q", {}, embed_fn=None), [])

    def test_rrf_top_score_matches_formula(self):
        """TDD(C1)：同一 chunk 两路第一 → RRF 分数应为 2/(k+1)，k=60。"""
        from retrieve import retrieve
        chunks = self._chunks()
        fused = retrieve(chunks, [1.0, 0.0], "磁盘",
                         {"bm25_weight": 0.4, "vector_weight": 0.6}, embed_fn=None)
        self.assertAlmostEqual(fused[0]["score"], 2.0 / 61.0, places=5)
        self.assertEqual(fused[0]["chunk"]["heading"], "磁盘")
        self.assertEqual(fused[0]["fusion"], "rrf")

    def test_rrf_rank_swap_ties_but_weighted_does_not(self):
        """TDD(C1)：两路排名互换的两文档，RRF 并列；加权(0.4/0.6)不并列。"""
        from retrieve import _rrf_scores
        bm25 = [100.0, 50.0]
        vec = [0.5, 0.9]  # A: bm25 rank1 / vec rank2；B: bm25 rank2 / vec rank1
        rrf = _rrf_scores(bm25, vec, k=60)
        self.assertAlmostEqual(rrf[0], rrf[1], places=9)
        # 加权
        wb, wv = 0.4, 0.6
        score_a = wb * (bm25[0] / 100.0) + wv * (vec[0] / 0.9)
        score_b = wb * (bm25[1] / 100.0) + wv * (vec[1] / 0.9)
        self.assertNotAlmostEqual(score_a, score_b, places=6)

    def test_weighted_fusion_still_available(self):
        """TDD(C1)：显式 fusion='weighted' 时保留原归一化加权行为。"""
        from retrieve import retrieve
        chunks = self._chunks()
        fused = retrieve(chunks, [1.0, 0.0], "磁盘",
                         {"bm25_weight": 0.4, "vector_weight": 0.6, "fusion": "weighted"},
                         embed_fn=None)
        self.assertEqual(fused[0]["fusion"], "weighted")
        self.assertAlmostEqual(fused[0]["score"], 1.0, places=3)

    def test_bm25_uses_term_frequency(self):
        """TDD(C2)：词频应参与 BM25（同一词出现 2 次的文档得分应更高）。"""
        from retrieve import _bm25_index, _bm25_scores
        chunks = [
            {"text": "磁盘 磁盘 磁盘 内存"},
            {"text": "磁盘 内存 网络 网络"},
        ]
        N, df, doc_tokens = _bm25_index(chunks)
        import math
        avgdl = sum(sum(t.values()) for t in doc_tokens) / max(N, 1)
        scores = _bm25_scores(["磁盘"], N, df, doc_tokens, avgdl)
        # 文档1 出现3次 > 文档2 出现1次
        self.assertGreater(scores[0], scores[1])


# ---------- 知识图谱 ----------
class TestKnowledgeGraph(unittest.TestCase):
    def _g(self):
        from graph import KnowledgeGraph
        return KnowledgeGraph(":memory:")

    def test_relation_type_preserved(self):
        """TDD(C3)：关系类型应保留真实动词（基于/包含），不塌缩成字面量「关系」。"""
        g = self._g()
        n = g.build([{"source": "s", "text": "openKylin 基于 Linux内核。RAG 包含 向量检索。"}])
        self.assertGreater(n, 0)
        rows = g.conn.execute("SELECT DISTINCT relation FROM triples").fetchall()
        rels = {r[0] for r in rows}
        self.assertIn("基于", rels)
        self.assertIn("包含", rels)
        self.assertNotIn("关系", rels)

    def test_clear_resets_triples(self):
        """TDD(D3)：clear() 应清空 triples，避免多次运行重复累积。"""
        g = self._g()
        g.build([{"source": "s", "text": "RAG 包含 向量检索。"}])
        self.assertGreater(g.count(), 0)
        g.clear()
        self.assertEqual(g.count(), 0)

    def test_build_after_clear_not_accumulate(self):
        g = self._g()
        g.build([{"source": "s", "text": "RAG 包含 向量检索。"}])
        n1 = g.count()
        g.clear()
        g.build([{"source": "s", "text": "RAG 包含 向量检索。"}])
        self.assertEqual(g.count(), n1)


# ---------- CLI / 入口 ----------
class TestCli(unittest.TestCase):
    def test_full_without_data_exits_2(self):
        """TDD(B5)：--mode full 缺 --data 时应友好报错并 exit 2，而非 TypeError。"""
        import subprocess
        r = subprocess.run(
            [sys.executable, os.path.join(SCRIPTS, "main.py"),
             "--mode", "full", "--query", "RAG是什么"],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            env={**os.environ, "PYTHONIOENCODING": "utf-8"}, timeout=30)
        self.assertEqual(r.returncode, 2)
        self.assertIn("--data", r.stdout + r.stderr)


# ---------- embed 模块级依赖 ----------
class TestEmbedModule(unittest.TestCase):
    def test_re_imported_at_module_level(self):
        """TDD(B2)：re 必须在模块级导入（ONNX 引擎 embed() 依赖）。"""
        import embed
        self.assertIn("re", vars(embed))


# ---------- fetch_model URL ----------
class TestFetchModel(unittest.TestCase):
    def test_build_mirror(self):
        """TDD(B4)：裸域名应补 https://，完整 URL 应保留，末尾 / 应去除。"""
        from fetch_model import _build_mirror
        self.assertEqual(_build_mirror("hf-mirror.com"), "https://hf-mirror.com")
        self.assertEqual(_build_mirror("https://hf-mirror.com/"), "https://hf-mirror.com")
        self.assertEqual(_build_mirror("https://hf-mirror.com"), "https://hf-mirror.com")


# ---------- intake ----------
class TestIntake(unittest.TestCase):
    def test_classify_ordinary(self):
        import intake as IN
        cfg = load_cfg()
        self.assertEqual(IN.classify_persona("我有一堆文档想做个问答助手", cfg), "ordinary")

    def test_classify_advanced(self):
        import intake as IN
        cfg = load_cfg()
        # 含 >=2 个技术词
        self.assertEqual(IN.classify_persona("用 embedding 和 chunk_size=256 做检索", cfg), "advanced")

    def test_run_intake_presets(self):
        import intake as IN
        cfg = load_cfg()
        r = IN.run_intake("我有一堆 openKylin 文档想做个问答助手", cfg)
        spec = r["project_spec"]
        self.assertEqual(spec["persona"], "ordinary")
        self.assertEqual(spec["params"]["chunk_size"], cfg["presets"]["chunk_size"])
        self.assertEqual(spec["params"]["top_k"], cfg["presets"]["retrieval_top_k"])

    def test_advanced_param_injection(self):
        """TDD：高级用户注入 chunk_size=256 top_k=10 必须真正生效（当前实现可能丢 top_k）。"""
        import intake as IN
        cfg = load_cfg()
        r = IN.run_intake("用 embedding 和 chunk_size=256 top_k=10 做检索", cfg)
        p = r["project_spec"]["params"]
        self.assertEqual(p["chunk_size"], 256, "chunk_size 注入失败")
        self.assertEqual(p["top_k"], 10, "top_k 注入失败（当前 key 不匹配 bug）")

    def test_weight_normalization(self):
        import intake as IN
        cfg = load_cfg()
        r = IN.run_intake("用 bm25_weight=0.2 vector_weight=0.6 做检索", cfg)
        p = r["project_spec"]["params"]
        self.assertAlmostEqual(p["bm25_weight"] + p["vector_weight"], 1.0, places=3)

    def test_warning_on_bad_overlap(self):
        """TDD：overlap >= chunk_size 应产生警告（当前实现 key 不匹配，可能漏报）。"""
        import intake as IN
        cfg = load_cfg()
        r = IN.run_intake("用 embedding chunk_size=100 overlap=200 做检索", cfg)
        warns = r["project_spec"]["warnings"]
        self.assertTrue(any("overlap" in w or "重叠" in w for w in warns),
                        "overlap>=chunk_size 警告缺失")


# ---------- embedder ----------
class TestEmbedder(unittest.TestCase):
    def test_lightweight_available_and_norm(self):
        from embed import LightweightEmbedder
        e = LightweightEmbedder(dim=256)
        self.assertTrue(e.available)
        v = e.embed("磁盘空间查看")
        self.assertEqual(len(v), 256)
        norm = sum(x * x for x in v) ** 0.5
        self.assertAlmostEqual(norm, 1.0, places=3)

    def test_build_falls_back_to_lightweight(self):
        """TDD(C7)：注入显式空环境 cfg（无 SDK、无 ONNX 模型）→ 稳定降级 lightweight。"""
        from embed import build_embedder
        cfg = {"engines": {"embedding": {"preferred": "openkylin-aisdk",
                                         "fallback": "lightweight",
                                         "local-onnx": {"model_dir": ""}}}}
        e, name = build_embedder(cfg, prefer_native=True)
        self.assertEqual(name, "lightweight")
        self.assertTrue(e.available)

    def test_cosine(self):
        from embed import cosine
        self.assertAlmostEqual(cosine([1, 0], [1, 0]), 1.0, places=3)
        self.assertAlmostEqual(cosine([1, 0], [0, 1]), 0.0, places=3)


# ---------- answer ----------
class TestAnswer(unittest.TestCase):
    def test_extractive_ranks_relevant(self):
        from answer import extractive_answer
        fused = [
            {"chunk": {"text": "使用 df -h 查看磁盘空间使用情况", "source": "/a.md", "heading": "磁盘"}},
            {"chunk": {"text": "今天天气晴朗适合出门散步", "source": "/b.md", "heading": "天气"}},
        ]
        r = extractive_answer("如何检查磁盘空间", fused)
        self.assertTrue(r["covered"])
        self.assertIn("df", r["text"])

    def test_extractive_no_hit(self):
        from answer import extractive_answer
        fused = [{"chunk": {"text": "完全无关内容xyz", "source": "/x.md", "heading": "x"}}]
        r = extractive_answer("火星移民计划", fused)
        self.assertFalse(r["covered"])

    def test_build_answerer_fallback_without_sdk_key(self):
        """TDD(C7/C6)：注入显式空环境 cfg（无 SDK、无 key）→ 稳定回退抽取式，与环境无关。"""
        from answer import build_answerer
        cfg = {"engines": {"generation": {"openkylin-gateway": {"api_key": ""}}}}
        gen, mode = build_answerer(cfg, prefer_native=True)
        self.assertIsNone(gen)
        self.assertEqual(mode, "extractive")

    def test_sdk_not_available_when_answer_unimplemented(self):
        """TDD(C6)：AISDKGenerator.answer() 未实现时不应视为可用，避免遮蔽 gateway。"""
        from answer import AISDKGenerator
        g = AISDKGenerator.__new__(AISDKGenerator)
        g._lib = object()  # 模拟库已加载
        g._session = object()
        self.assertFalse(g.available)

    def test_gateway_answer_returns_sources(self):
        """TDD(B1)：Gateway 生成式回答应返回 sources（与抽取式结构一致）。"""
        import unittest.mock as mock
        from answer import OpenKylinGatewayGenerator
        g = OpenKylinGatewayGenerator("http://x/v1", "m", "real-api-key-123")
        self.assertTrue(g.available)
        fake = mock.MagicMock()
        fake.read.return_value = json.dumps(
            {"choices": [{"message": {"content": "答案"}}]}).encode("utf-8")
        ctx = fake.__enter__.return_value = fake
        fake.__exit__.return_value = False
        with mock.patch("urllib.request.urlopen", return_value=fake):
            ans = g.answer("q", [{"source": "/a.md", "heading": "H", "text": "内容"}])
        self.assertIn("sources", ans)
        self.assertEqual(ans["sources"], [("/a.md", "H")])


# ---------- report ----------
class TestReport(unittest.TestCase):
    def _base_args(self):
        return {
            "intake": {"project_spec": {"data_source": "文档", "use_case": "问答",
                                        "persona": "ordinary", "warnings": []},
                       "guidance_depth": "full"},
            "docs": [{"path": "/a.md", "title": "a", "text": "t"}],
            "chunks": [{"source": "/a.md", "heading": "H", "seq": 1, "text": "df -h"}],
            "fused": [{"chunk": {"source": "/a.md", "heading": "H", "seq": 1, "text": "df -h"},
                       "score": 0.9, "bm25": 0.8, "vec": 0.9}],
            "params": {"chunk_size": 512, "chunk_overlap": 64, "bm25_weight": 0.4,
                       "vector_weight": 0.6, "top_k": 5, "min_hit_score": 0.02,
                       "fusion": "rrf"},
        }

    def _write(self, **over):
        import report as RP
        a = self._base_args()
        a.update(over)
        with tempfile.TemporaryDirectory() as td:
            out = os.path.join(td, "r.md")
            RP.write_report(a["intake"], "lightweight", "extractive", a["docs"],
                            a["chunks"], a["fused"], a["ans"], a["params"], td, out)
            with open(out, "r", encoding="utf-8") as f:
                return f.read()

    def test_report_writes_file(self):
        body = self._write(
            ans={"text": "用 df -h 查看磁盘", "sources": [("H", "/a.md")], "mode": "extractive"})
        self.assertIn("# openKylin RAG 构建报告", body)
        self.assertIn("df -h", body)
        self.assertIn("引用来源", body)

    def test_report_handles_answer_without_sources(self):
        """TDD(B1)：Gateway 回答无 sources 键时报告不应 KeyError。"""
        body = self._write(
            ans={"text": "用 df -h 查看磁盘", "mode": "gateway", "covered": True})
        self.assertIn("df -h", body)

    def test_report_shows_rrf_fusion(self):
        """TDD(C1)：RRF 模式下报告应体现融合方式而非固定权重百分比。"""
        body = self._write(
            ans={"text": "x", "sources": [], "mode": "extractive"})
        self.assertIn("RRF", body)


if __name__ == "__main__":
    unittest.main(verbosity=2)
