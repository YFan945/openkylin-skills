#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
test_rag.py 鈥?ai-rag-build 鍗曞厓娴嬭瘯锛坰tdlib unittest锛岄浂渚濊禆锛?瑕嗙洊锛歵extutil / chunk / store 寰€杩?/ retrieve 鍙岃矾铻嶅悎 / intake 鍙屼汉鏍间笌鍙傛暟娉ㄥ叆 /
      embedder 闄嶇骇閾?/ answer 鎶藉彇寮忎笌寮曟搸閫夋嫨 / report 鐢熸垚銆?杩愯锛歱ython3 -m unittest tests.test_rag -v
"""
import os
import sys
import unittest
import tempfile
import json

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)          # skills/ai/ai-rag-build/
SCRIPTS = os.path.join(ROOT, "scripts")
sys.path.insert(0, SCRIPTS)


def load_cfg():
    with open(os.path.join(ROOT, "config.json"), "r", encoding="utf-8") as f:
        return json.load(f)


# ---------- textutil ----------
class TestTextUtil(unittest.TestCase):
    def test_cjk_bigram(self):
        from textutil import tokenize
        toks = tokenize("纾佺洏")
        self.assertIn("纾?, toks)
        self.assertIn("鐩?, toks)
        self.assertIn("纾佺洏", toks)

    def test_latin_lowercase(self):
        from textutil import tokenize
        toks = tokenize("openKylin")
        self.assertIn("openkylin", toks)

    def test_stopwords_dropped(self):
        from textutil import tokenize
        toks = tokenize("鐨?)
        self.assertEqual([t for t in toks if t == "鐨?], [])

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
        self.assertGreater(len(seen), 80)  # 鏁ｅ垪鍒嗘暎锛屼笉搴斿ぇ閲忕鎾?

# ---------- chunk ----------
class TestChunk(unittest.TestCase):
    def test_split_by_headings(self):
        from chunk import split_by_headings
        text = "# 鏍囬涓€\n姝ｆ枃涓€\n## 瀛愭爣棰榎n姝ｆ枃浜孿n绾枃鏈"
        secs = split_by_headings(text)
        titles = [t for _, t, _ in secs]
        self.assertIn("鏍囬涓€", titles)
        self.assertIn("瀛愭爣棰?, titles)

    def test_chunk_by_heading_small(self):
        from chunk import chunk_docs
        docs = [{"path": "/a.md", "text": "# 纾佺洏\ndf -h 鏌ョ湅纾佺洏\n# 鍐呭瓨\nfree -m 鏌ョ湅鍐呭瓨"}]
        chunks = chunk_docs(docs, chunk_size=512, overlap=64, max_chars_per_chunk=800)
        headings = [c["heading"] for c in chunks]
        self.assertIn("纾佺洏", headings)
        self.assertIn("鍐呭瓨", headings)
        self.assertTrue(all(c["seq"] > 0 for c in chunks))

    def test_long_section_subsplit(self):
        from chunk import chunk_docs
        long_body = "瀛? * 1200
        docs = [{"path": "/b.md", "text": "# 澶ц妭\n" + long_body}]
        chunks = chunk_docs(docs, chunk_size=512, overlap=64, max_chars_per_chunk=800)
        self.assertGreaterEqual(len(chunks), 2)
        # 姣忎釜鍒嗗潡涓嶈秴杩?max_chars_per_chunk
        for c in chunks:
            self.assertLessEqual(len(c["text"]), 800)

    def test_plain_text_no_heading(self):
        from chunk import chunk_docs
        docs = [{"path": "/c.txt", "text": "绾枃鏈棤鏍囬 " * 100}]
        chunks = chunk_docs(docs, chunk_size=200, overlap=20, max_chars_per_chunk=800)
        self.assertGreater(len(chunks), 1)
        self.assertTrue(all(c["heading"] == "鍏ㄦ枃" for c in chunks))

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
                {"source": "/a.md", "heading": "H1", "seq": 1, "text": "df -h 鏌ョ湅纾佺洏"},
                {"source": "/a.md", "heading": "H2", "seq": 2, "text": "free -m 鏌ョ湅鍐呭瓨"},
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
            {"id": 1, "source": "/a", "heading": "纾佺洏", "seq": 1,
             "text": "df -h 鏌ョ湅纾佺洏绌洪棿", "vector": [1.0, 0.0]},
            {"id": 2, "source": "/a", "heading": "鍐呭瓨", "seq": 2,
             "text": "free -m 鏌ョ湅鍐呭瓨鍗犵敤", "vector": [0.0, 1.0]},
            {"id": 3, "source": "/a", "heading": "鍏朵粬", "seq": 3,
             "text": "浠婂ぉ澶╂皵寰堝ソ閫傚悎鍑洪棬鏁ｆ", "vector": [0.5, 0.5]},
        ]

    def test_disk_query_ranks_disk_first(self):
        from retrieve import retrieve, top_k
        chunks = self._chunks()
        fused = retrieve(chunks, [1.0, 0.0], "濡備綍妫€鏌ョ鐩樼┖闂?,
                         {"bm25_weight": 0.4, "vector_weight": 0.6, "min_hit_score": 0.02},
                         embed_fn=None)
        top = top_k(fused, 3)
        self.assertEqual(top[0]["chunk"]["heading"], "纾佺洏")
        self.assertGreater(top[0]["score"], top[-1]["score"])

    def test_empty_chunks(self):
        from retrieve import retrieve
        self.assertEqual(retrieve([], [1, 0], "q", {}, embed_fn=None), [])

    def test_score_normalized(self):
        from retrieve import retrieve
        chunks = self._chunks()
        fused = retrieve(chunks, [1.0, 0.0], "纾佺洏",
                         {"bm25_weight": 0.4, "vector_weight": 0.6}, embed_fn=None)
        # 鏈€楂樺垎搴斿綊涓€鍖栧埌鎺ヨ繎 1
        self.assertAlmostEqual(fused[0]["score"], 1.0, places=3)


# ---------- intake ----------
class TestIntake(unittest.TestCase):
    def test_classify_ordinary(self):
        import intake as IN
        cfg = load_cfg()
        self.assertEqual(IN.classify_persona("鎴戞湁涓€鍫嗘枃妗ｆ兂鍋氫釜闂瓟鍔╂墜", cfg), "ordinary")

    def test_classify_advanced(self):
        import intake as IN
        cfg = load_cfg()
        # 鍚?>=2 涓妧鏈瘝
        self.assertEqual(IN.classify_persona("鐢?embedding 鍜?chunk_size=256 鍋氭绱?, cfg), "advanced")

    def test_run_intake_presets(self):
        import intake as IN
        cfg = load_cfg()
        r = IN.run_intake("鎴戞湁涓€鍫?openKylin 鏂囨。鎯冲仛涓棶绛斿姪鎵?, cfg)
        spec = r["project_spec"]
        self.assertEqual(spec["persona"], "ordinary")
        self.assertEqual(spec["params"]["chunk_size"], cfg["presets"]["chunk_size"])
        self.assertEqual(spec["params"]["top_k"], cfg["presets"]["retrieval_top_k"])

    def test_advanced_param_injection(self):
        """TDD锛氶珮绾х敤鎴锋敞鍏?chunk_size=256 top_k=10 蹇呴』鐪熸鐢熸晥锛堝綋鍓嶅疄鐜板彲鑳戒涪 top_k锛夈€?""
        import intake as IN
        cfg = load_cfg()
        r = IN.run_intake("鐢?embedding 鍜?chunk_size=256 top_k=10 鍋氭绱?, cfg)
        p = r["project_spec"]["params"]
        self.assertEqual(p["chunk_size"], 256, "chunk_size 娉ㄥ叆澶辫触")
        self.assertEqual(p["top_k"], 10, "top_k 娉ㄥ叆澶辫触锛堝綋鍓?key 涓嶅尮閰?bug锛?)

    def test_weight_normalization(self):
        import intake as IN
        cfg = load_cfg()
        r = IN.run_intake("鐢?bm25_weight=0.2 vector_weight=0.6 鍋氭绱?, cfg)
        p = r["project_spec"]["params"]
        self.assertAlmostEqual(p["bm25_weight"] + p["vector_weight"], 1.0, places=3)

    def test_warning_on_bad_overlap(self):
        """TDD锛歰verlap >= chunk_size 搴斾骇鐢熻鍛婏紙褰撳墠瀹炵幇 key 涓嶅尮閰嶏紝鍙兘婕忔姤锛夈€?""
        import intake as IN
        cfg = load_cfg()
        r = IN.run_intake("鐢?embedding chunk_size=100 overlap=200 鍋氭绱?, cfg)
        warns = r["project_spec"]["warnings"]
        self.assertTrue(any("overlap" in w or "閲嶅彔" in w for w in warns),
                        "overlap>=chunk_size 璀﹀憡缂哄け")


# ---------- embedder ----------
class TestEmbedder(unittest.TestCase):
    def test_lightweight_available_and_norm(self):
        from embed import LightweightEmbedder
        e = LightweightEmbedder(dim=256)
        self.assertTrue(e.available)
        v = e.embed("纾佺洏绌洪棿鏌ョ湅")
        self.assertEqual(len(v), 256)
        norm = sum(x * x for x in v) ** 0.5
        self.assertAlmostEqual(norm, 1.0, places=3)

    def test_build_falls_back_to_lightweight(self):
        from embed import build_embedder
        cfg = load_cfg()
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
            {"chunk": {"text": "浣跨敤 df -h 鏌ョ湅纾佺洏绌洪棿浣跨敤鎯呭喌", "source": "/a.md", "heading": "纾佺洏"}},
            {"chunk": {"text": "浠婂ぉ澶╂皵鏅存湕閫傚悎鍑洪棬鏁ｆ", "source": "/b.md", "heading": "澶╂皵"}},
        ]
        r = extractive_answer("濡備綍妫€鏌ョ鐩樼┖闂?, fused)
        self.assertTrue(r["covered"])
        self.assertIn("df", r["text"])

    def test_extractive_no_hit(self):
        from answer import extractive_answer
        fused = [{"chunk": {"text": "瀹屽叏鏃犲叧鍐呭xyz", "source": "/x.md", "heading": "x"}}]
        r = extractive_answer("鐏槦绉绘皯璁″垝", fused)
        self.assertFalse(r["covered"])

    def test_build_answerer_fallback(self):
        from answer import build_answerer
        cfg = load_cfg()
        gen, mode = build_answerer(cfg, prefer_native=True)
        # 鏃?key銆佹棤 native SDK -> 鍥為€€鎶藉彇寮?        self.assertIsNone(gen)
        self.assertEqual(mode, "extractive")


# ---------- report ----------
class TestReport(unittest.TestCase):
    def test_report_writes_file(self):
        import report as RP
        intake = {"project_spec": {"data_source": "鏂囨。", "use_case": "闂瓟",
                                   "persona": "ordinary", "warnings": []},
                  "guidance_depth": "full"}
        docs = [{"path": "/a.md", "title": "a", "text": "t"}]
        chunks = [{"source": "/a.md", "heading": "H", "seq": 1, "text": "df -h"}]
        fused = [{"chunk": chunks[0], "score": 0.9, "bm25": 0.8, "vec": 0.9}]
        ans = {"text": "鐢?df -h 鏌ョ湅纾佺洏", "sources": [("H", "/a.md")], "mode": "extractive"}
        params = {"chunk_size": 512, "chunk_overlap": 64, "bm25_weight": 0.4,
                  "vector_weight": 0.6, "top_k": 5, "min_hit_score": 0.02}
        with tempfile.TemporaryDirectory() as td:
            out = os.path.join(td, "r.md")
            RP.write_report(intake, "lightweight", "extractive", docs, chunks,
                            fused, ans, params, td, out)
            with open(out, "r", encoding="utf-8") as f:
                body = f.read()
        self.assertIn("# openKylin RAG 鏋勫缓鎶ュ憡", body)
        self.assertIn("df -h", body)
        self.assertIn("寮曠敤鏉ユ簮", body)


if __name__ == "__main__":
    unittest.main(verbosity=2)
