#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""session_guard 单元测试（stdlib unittest，零第三方依赖）。

覆盖本轮修复：
  D1  _activate 轮询含等待；time 为模块级
  D2  _cleanup_artifacts 清理截图与自建目录；agent / keep-shot / --evidence-dir 均不清理

运行：
    python3 -m unittest discover -s tests -v
"""

import inspect
import os
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.abspath(os.path.join(HERE, "..", "scripts")))

import session_guard as sg  # noqa: E402

PROPS = {
    "Id": "1", "Name": "tester", "Type": "wayland", "Class": "user",
    "State": "active", "Active": "yes", "LockedHint": "no",
    "Remote": "no", "Seat": "seat0", "Leader": "100",
}


def _fake_capture(result, leader, edir, keep_shot=False):
    """确定性的截图替身：产出一个小 PNG，并按 keep_shot 决定是否登记清理。"""
    os.makedirs(edir, exist_ok=True)
    p = os.path.join(edir, "shot-1.png")
    with open(p, "wb") as f:
        f.write(b"\x89PNG\r\n")
    if not keep_shot:
        result["_cleanup_shot"] = p
    result["shot"] = p
    return p


class MockedGuardCase(unittest.TestCase):
    """把 logind / 截图替换为确定性 mock，只验证清理与判定分支。"""

    def setUp(self):
        self._orig = (sg._have, sg.resolve_session, sg._show_session,
                      sg._run, sg._capture, sg._dhash_detect)
        sg._have = lambda c: True
        sg.resolve_session = lambda s, u: ("1", "")
        sg._show_session = lambda sid, props: (dict(PROPS), "")
        sg._run = lambda cmd, env=None, timeout=30: (0, "", "")
        sg._capture = _fake_capture
        sg._dhash_detect = (
            lambda shot, bd, mld=12, mg=8, script_dir=None: ("UNLOCKED", {}, ""))

    def tearDown(self):
        (sg._have, sg.resolve_session, sg._show_session,
         sg._run, sg._capture, sg._dhash_detect) = self._orig


class TestCleanupArtifacts(unittest.TestCase):
    def test_deletes_shot_and_own_dir(self):
        d = tempfile.mkdtemp()
        f = os.path.join(d, "shot-1.png")
        with open(f, "w") as fh:
            fh.write("x")
        sg._cleanup_artifacts({"_cleanup_shot": f, "_cleanup_dir": d})
        self.assertFalse(os.path.exists(f))
        self.assertFalse(os.path.exists(d))

    def test_empty_result_is_noop(self):
        sg._cleanup_artifacts({})  # 不应抛异常

    def test_missing_paths_tolerated(self):
        sg._cleanup_artifacts({"_cleanup_shot": "/nonexistent/x.png",
                               "_cleanup_dir": "/nonexistent/dir"})


class TestActivateWaits(unittest.TestCase):
    def test_activate_has_sleep_in_loop(self):
        self.assertIn("time.sleep", inspect.getsource(sg._activate))

    def test_time_imported_at_module_level(self):
        self.assertTrue(hasattr(sg, "time"))

    def test_no_function_local_import_time(self):
        src = inspect.getsource(sg._guard)
        self.assertNotIn("import time", src)


class TestRetentionModes(MockedGuardCase):
    def _track(self, d):
        self.addCleanup(lambda: shutil.rmtree(d, ignore_errors=True))

    def test_agent_mode_keeps_shot(self):
        r = sg.main(lock_mode="agent")
        self._track(os.path.dirname(r["shot"]))
        self.assertEqual(r["verdict"], "NEEDS_VISUAL")
        self.assertTrue(os.path.exists(r["shot"]),
                        "agent 模式截图必须保留供多模态判读")

    def test_dhash_mode_cleans_shot_and_dir(self):
        r = sg.main(lock_mode="dhash", baseline_dir="/tmp/baselines")
        self.assertFalse(os.path.exists(r["shot"]), "dhash 模式截图应被清理")
        self.assertFalse(os.path.exists(os.path.dirname(r["shot"])),
                         "dhash 模式自建临时目录应被清理")

    def test_dhash_keep_shot_retains(self):
        r = sg.main(lock_mode="dhash", baseline_dir="/tmp/baselines",
                    keep_shot=True)
        self._track(os.path.dirname(r["shot"]))
        self.assertTrue(os.path.exists(r["shot"]))

    def test_user_evidence_dir_never_deleted(self):
        d = tempfile.mkdtemp()
        self._track(d)
        r = sg.main(lock_mode="dhash", baseline_dir="/tmp/baselines",
                    evidence_dir=d)
        self.assertTrue(os.path.exists(d), "调用方 --evidence-dir 不应被删")


class TestMainContract(unittest.TestCase):
    def test_signature_stable(self):
        params = list(inspect.signature(sg.main).parameters)
        self.assertEqual(params[0], "session")
        for k in ("recover", "unlock", "lock_mode", "evidence_dir", "keep_shot"):
            self.assertIn(k, params)

    def test_main_accepts_extra_kwargs(self):
        params = inspect.signature(sg.main).parameters
        self.assertTrue(any(p.kind == inspect.Parameter.VAR_KEYWORD
                            for p in params.values()),
                        "main 需 **_extra 以适配 Script.module 按名传参")


if __name__ == "__main__":
    unittest.main()
