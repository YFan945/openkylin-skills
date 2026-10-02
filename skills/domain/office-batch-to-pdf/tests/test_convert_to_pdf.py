#!/usr/bin/env python3
# Copyright (c) 2026 office-batch-to-pdf contributors
# SPDX-License-Identifier: MulanPSL-2.0

import importlib.util
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "convert_to_pdf.py"
SPEC = importlib.util.spec_from_file_location("convert_to_pdf", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(MODULE)


class ConversionTests(unittest.TestCase):
    def test_collects_supported_files_recursively_and_skips_old_results(self):
        with tempfile.TemporaryDirectory() as temp_name:
            root = Path(temp_name)
            (root / "会议.docx").write_bytes(b"docx")
            (root / "忽略.txt").write_text("text", encoding="utf-8")
            nested = root / "子目录"
            nested.mkdir()
            (nested / "数据.xlsx").write_bytes(b"xlsx")
            old_results = root / MODULE.DEFAULT_OUTPUT_NAME
            old_results.mkdir()
            (old_results / "不要重复处理.pptx").write_bytes(b"pptx")

            collected = MODULE.collect_documents(root)

            self.assertEqual(
                {item.name for item in collected},
                {"会议.docx", "数据.xlsx"},
            )

    def test_unique_path_uses_human_readable_suffix(self):
        with tempfile.TemporaryDirectory() as temp_name:
            root = Path(temp_name)
            original = root / "报告.pdf"
            original.write_bytes(b"first")
            (root / "报告 (2).pdf").write_bytes(b"second")

            self.assertEqual(MODULE.unique_path(original).name, "报告 (3).pdf")

    def test_unique_output_directory_never_reuses_existing_folder(self):
        with tempfile.TemporaryDirectory() as temp_name:
            root = Path(temp_name)
            original = root / MODULE.DEFAULT_OUTPUT_NAME
            original.mkdir()

            self.assertEqual(
                MODULE.unique_directory(original).name,
                f"{MODULE.DEFAULT_OUTPUT_NAME} (2)",
            )

    def test_unique_path_has_a_bounded_search(self):
        with tempfile.TemporaryDirectory() as temp_name:
            root = Path(temp_name)
            candidate = root / "报告.pdf"
            candidate.write_bytes(b"original")
            (root / "报告 (2).pdf").write_bytes(b"second")
            (root / "报告 (3).pdf").write_bytes(b"third")

            with mock.patch.object(MODULE, "MAX_UNIQUE_NAME_ATTEMPTS", 2):
                with self.assertRaises(RuntimeError):
                    MODULE.unique_path(candidate)

    def test_conversion_moves_generated_pdf_without_overwriting(self):
        with tempfile.TemporaryDirectory() as temp_name:
            root = Path(temp_name)
            source = root / "报告.docx"
            source.write_bytes(b"source")
            target = root / "out" / "报告.pdf"
            target.parent.mkdir()
            target.write_bytes(b"existing")

            def fake_run(command, **_kwargs):
                output_dir = Path(command[command.index("--outdir") + 1])
                input_path = Path(command[-1])
                (output_dir / f"{input_path.stem}.pdf").write_bytes(b"converted")
                return SimpleNamespace(returncode=0, stdout="converted", stderr="")

            with mock.patch.object(MODULE.subprocess, "run", side_effect=fake_run):
                result = MODULE.convert_document(source, target, "soffice", 30)

            self.assertEqual(result["status"], "success")
            generated = Path(result["output"])
            self.assertEqual(generated.name, "报告 (2).pdf")
            self.assertEqual(target.read_bytes(), b"existing")
            self.assertEqual(generated.read_bytes(), b"converted")

    def test_build_command_uses_isolated_profile_and_headless_mode(self):
        with tempfile.TemporaryDirectory() as temp_name:
            root = Path(temp_name)
            command = MODULE.build_command(
                "libreoffice",
                root / "input.docx",
                root / "output",
                root / "profile",
            )

            self.assertIn("--headless", command)
            self.assertIn("--convert-to", command)
            self.assertIn("pdf", command)
            self.assertTrue(
                any(item.startswith("-env:UserInstallation=file:") for item in command)
            )


if __name__ == "__main__":
    unittest.main()
