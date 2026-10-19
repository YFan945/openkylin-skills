#!/usr/bin/env python3
# Copyright (c) 2026 office-batch-to-pdf contributors
# SPDX-License-Identifier: MulanPSL-2.0
"""Batch-convert office documents to PDF with LibreOffice.

The script uses only the Python standard library. LibreOffice provides the
document rendering engine and is launched in headless mode with an isolated
temporary profile so it does not interfere with an open desktop session.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Sequence


SKILL_VERSION = "1.0.0"
DEFAULT_OUTPUT_NAME = "PDF转换结果"
REPORT_NAME = "转换报告.json"
MAX_UNIQUE_NAME_ATTEMPTS = 10_000

SUPPORTED_FORMATS = {
    ".doc": "文字文档",
    ".docx": "文字文档",
    ".odt": "文字文档",
    ".rtf": "文字文档",
    ".ppt": "演示文稿",
    ".pptx": "演示文稿",
    ".odp": "演示文稿",
    ".xls": "电子表格",
    ".xlsx": "电子表格",
    ".ods": "电子表格",
}


class ConversionError(RuntimeError):
    """A document could not be converted."""


def json_print(payload: dict) -> None:
    print(json.dumps(payload, ensure_ascii=False, indent=2))


def find_libreoffice(explicit: Optional[str] = None) -> Optional[str]:
    """Return the LibreOffice executable path, if available."""
    if explicit:
        candidate = Path(explicit).expanduser()
        if candidate.is_file():
            return str(candidate.resolve())
        resolved = shutil.which(explicit)
        return resolved

    for command in ("libreoffice", "soffice"):
        resolved = shutil.which(command)
        if resolved:
            return resolved
    return None


def libreoffice_version(executable: str) -> Optional[str]:
    try:
        result = subprocess.run(
            [executable, "--headless", "--version"],
            capture_output=True,
            text=True,
            timeout=15,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    output = (result.stdout or result.stderr).strip()
    return output or None


def environment_report(explicit: Optional[str] = None) -> dict:
    executable = find_libreoffice(explicit)
    return {
        "ok": executable is not None,
        "skill_version": SKILL_VERSION,
        "python_version": ".".join(str(part) for part in sys.version_info[:3]),
        "libreoffice_path": executable,
        "libreoffice_version": libreoffice_version(executable) if executable else None,
        "supported_extensions": sorted(SUPPORTED_FORMATS),
        "message": (
            "环境检查通过，可以转换文档。"
            if executable
            else "未找到 LibreOffice。请先安装 libreoffice 后重试。"
        ),
    }


def is_supported(path: Path) -> bool:
    return path.is_file() and path.suffix.lower() in SUPPORTED_FORMATS


def is_result_directory(name: str) -> bool:
    return name == DEFAULT_OUTPUT_NAME or (
        name.startswith(f"{DEFAULT_OUTPUT_NAME} (") and name.endswith(")")
    )


def collect_documents(source: Path, recursive: bool = True) -> List[Path]:
    """Collect supported documents without re-reading prior result folders."""
    if source.is_file():
        return [source] if is_supported(source) else []
    if not source.is_dir():
        return []

    documents: List[Path] = []
    if recursive:
        for root, directories, filenames in os.walk(source, followlinks=False):
            directories[:] = sorted(
                (
                    name
                    for name in directories
                    if not is_result_directory(name)
                ),
                key=str.casefold,
            )
            root_path = Path(root)
            for filename in sorted(filenames, key=str.casefold):
                candidate = root_path / filename
                if is_supported(candidate):
                    documents.append(candidate)
    else:
        documents.extend(
            item
            for item in source.iterdir()
            if is_supported(item)
        )
    return sorted(documents, key=lambda item: str(item).casefold())


def unique_path(candidate: Path) -> Path:
    """Return candidate or a sibling with a human-readable numeric suffix."""
    if not candidate.exists():
        return candidate
    for index in range(2, MAX_UNIQUE_NAME_ATTEMPTS + 2):
        renamed = candidate.with_name(f"{candidate.stem} ({index}){candidate.suffix}")
        if not renamed.exists():
            return renamed
    raise RuntimeError(f"无法为输出文件生成唯一名称：{candidate}")


def unique_directory(candidate: Path) -> Path:
    if not candidate.exists():
        return candidate
    for index in range(2, MAX_UNIQUE_NAME_ATTEMPTS + 2):
        renamed = candidate.with_name(f"{candidate.name} ({index})")
        if not renamed.exists():
            return renamed
    raise RuntimeError(f"无法为结果文件夹生成唯一名称：{candidate}")


def shorten_error(text: str, limit: int = 600) -> str:
    compact = " ".join(text.split())
    if len(compact) <= limit:
        return compact
    return compact[: limit - 1] + "…"


def build_command(
    executable: str,
    source: Path,
    output_directory: Path,
    profile_directory: Path,
) -> List[str]:
    return [
        executable,
        "--headless",
        "--nologo",
        "--nodefault",
        "--nofirststartwizard",
        "--norestore",
        f"-env:UserInstallation={profile_directory.resolve().as_uri()}",
        "--convert-to",
        "pdf",
        "--outdir",
        str(output_directory),
        str(source),
    ]


def convert_document(
    source: Path,
    target: Path,
    executable: str,
    timeout_seconds: int,
) -> dict:
    """Convert one document and return a serializable result record."""
    started = datetime.now(timezone.utc)
    record = {
        "source": str(source),
        "output": str(target),
        "format": source.suffix.lower(),
        "status": "failed",
        "message": "",
    }

    try:
        with tempfile.TemporaryDirectory(prefix="office-batch-to-pdf-") as temp_name:
            temp_root = Path(temp_name)
            converted_directory = temp_root / "converted"
            profile_directory = temp_root / "profile"
            converted_directory.mkdir()
            profile_directory.mkdir()

            command = build_command(
                executable,
                source.resolve(),
                converted_directory.resolve(),
                profile_directory.resolve(),
            )
            completed = subprocess.run(
                command,
                capture_output=True,
                text=True,
                timeout=timeout_seconds,
                check=False,
            )

            expected = converted_directory / f"{source.stem}.pdf"
            if not expected.is_file():
                generated = sorted(converted_directory.glob("*.pdf"))
                if len(generated) == 1:
                    expected = generated[0]
                else:
                    details = completed.stderr or completed.stdout or "LibreOffice 未生成 PDF 文件"
                    raise ConversionError(shorten_error(details))

            target.parent.mkdir(parents=True, exist_ok=True)
            final_target = unique_path(target)
            shutil.move(str(expected), str(final_target))
            record["output"] = str(final_target)
            record["status"] = "success"
            record["message"] = "转换成功"
    except subprocess.TimeoutExpired:
        record["message"] = f"转换超时（超过 {timeout_seconds} 秒）"
    except (ConversionError, OSError, shutil.Error) as error:
        record["message"] = shorten_error(str(error)) or "转换失败"

    elapsed = datetime.now(timezone.utc) - started
    record["elapsed_seconds"] = round(elapsed.total_seconds(), 3)
    return record


def relative_parent(document: Path, source: Path) -> Path:
    if source.is_file():
        return Path()
    return document.relative_to(source).parent


def create_report(
    source: Path,
    output_directory: Path,
    results: Sequence[dict],
    executable: str,
) -> dict:
    succeeded = sum(item["status"] == "success" for item in results)
    failed = len(results) - succeeded
    return {
        "skill": "office-batch-to-pdf",
        "version": SKILL_VERSION,
        "created_at": datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds"),
        "source": str(source),
        "output_directory": str(output_directory),
        "libreoffice_path": executable,
        "summary": {
            "total": len(results),
            "succeeded": succeeded,
            "failed": failed,
        },
        "results": list(results),
    }


def write_report(report: dict, output_directory: Path) -> Path:
    report_path = output_directory / REPORT_NAME
    report_path.write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return report_path


def default_output_candidate(source: Path) -> Path:
    parent = source.parent if source.is_file() else source
    return parent / DEFAULT_OUTPUT_NAME


def parse_args(argv: Optional[Iterable[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="在 openKylin 上批量将办公文档转换为 PDF。"
    )
    parser.add_argument("source", nargs="?", help="一个文档或文件夹路径")
    parser.add_argument(
        "--output-dir",
        help="结果文件夹名称或路径；已存在时会自动创建带编号的新文件夹",
    )
    parser.add_argument(
        "--no-recursive",
        action="store_true",
        help="只转换指定文件夹第一层，不处理子文件夹",
    )
    parser.add_argument(
        "--timeout",
        type=int,
        default=120,
        help="每个文档的最长转换秒数（默认：120）",
    )
    parser.add_argument(
        "--libreoffice",
        help="LibreOffice 可执行文件路径；通常无需指定",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="只检查运行环境，不转换文件",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="以 JSON 输出结果，便于 RPA 节点读取",
    )
    return parser.parse_args(argv)


def run(argv: Optional[Iterable[str]] = None) -> int:
    args = parse_args(argv)

    if args.check:
        report = environment_report(args.libreoffice)
        json_print(report)
        return 0 if report["ok"] else 4

    if not args.source:
        json_print({"ok": False, "message": "请提供一个文档或文件夹路径。"})
        return 1
    if args.timeout < 1:
        json_print({"ok": False, "message": "--timeout 必须大于 0。"})
        return 1

    source = Path(args.source).expanduser().resolve()
    if not source.exists():
        json_print({"ok": False, "message": f"路径不存在：{source}"})
        return 1

    documents = collect_documents(source, recursive=not args.no_recursive)
    if not documents:
        json_print(
            {
                "ok": False,
                "message": "没有找到可转换的办公文档。",
                "source": str(source),
                "supported_extensions": sorted(SUPPORTED_FORMATS),
            }
        )
        return 3

    executable = find_libreoffice(args.libreoffice)
    if not executable:
        json_print(environment_report(args.libreoffice))
        return 4

    if args.output_dir:
        raw_output = Path(args.output_dir).expanduser()
        if not raw_output.is_absolute():
            base = source.parent if source.is_file() else source
            raw_output = base / raw_output
        output_directory = unique_directory(raw_output.resolve())
    else:
        output_directory = unique_directory(default_output_candidate(source))
    try:
        output_directory.mkdir(parents=True, exist_ok=False)
    except OSError as error:
        json_print(
            {
                "ok": False,
                "message": f"无法创建结果文件夹：{shorten_error(str(error))}",
                "output_directory": str(output_directory),
            }
        )
        return 1

    results: List[Dict] = []
    for document in documents:
        target_parent = output_directory / relative_parent(document, source)
        target = target_parent / f"{document.stem}.pdf"
        results.append(
            convert_document(
                document,
                target,
                executable,
                timeout_seconds=args.timeout,
            )
        )

    report = create_report(source, output_directory, results, executable)
    try:
        report_path = write_report(report, output_directory)
    except OSError as error:
        report["ok"] = False
        report["message"] = f"PDF 已处理，但无法写入转换报告：{shorten_error(str(error))}"
        json_print(report)
        return 2
    report["report_file"] = str(report_path)
    report["ok"] = report["summary"]["failed"] == 0

    if args.json:
        json_print(report)
    else:
        summary = report["summary"]
        print(
            f"转换完成：成功 {summary['succeeded']} 个，失败 {summary['failed']} 个。\n"
            f"结果文件夹：{output_directory}\n"
            f"转换报告：{report_path}"
        )
    return 0 if report["ok"] else 2


if __name__ == "__main__":
    raise SystemExit(run())
