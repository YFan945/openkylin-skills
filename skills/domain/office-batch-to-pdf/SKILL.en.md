---
name: office-batch-to-pdf
description: Convert Word, PowerPoint, Excel, and OpenDocument files to PDF on openKylin. Use for a single local file or recursive folder conversion while preserving originals and collecting results in a new folder.
x-astron-category: office-automation
x-astron-min-version: "1.0"
---

# Office Batch to PDF

Use Astron Agent's native RPA local-command node to invoke the bundled Python script on openKylin. The script discovers documents, creates a fresh result directory, avoids overwrites, and reports outcomes. LibreOffice performs the local PDF rendering in headless mode.

## Use Cases

- Convert one DOC, DOCX, PPT, PPTX, XLS, or XLSX file to PDF
- Recursively convert supported documents in a folder and its subfolders
- Convert ODT, ODP, ODS, and RTF files
- Keep all originals and produce a machine-readable conversion report

## Input

Obtain `source`, a local document or directory path, from the user. If the user did not provide a path, ask for it; never guess or scan unrelated directories.

Recursion is enabled by default. An output directory is optional; otherwise the script creates `PDF转换结果` beside or inside the source location.

## Supported Inputs

| Category | Extensions |
|---|---|
| Text documents | `.doc`, `.docx`, `.odt`, `.rtf` |
| Presentations | `.ppt`, `.pptx`, `.odp` |
| Spreadsheets | `.xls`, `.xlsx`, `.ods` |

All outputs are PDF. Password-protected, damaged, or unreadable files are reported as failures without stopping the remaining batch.

## Workflow

### 1. Check the environment

Run from this skill directory through Astron Agent's native RPA local-command capability:

```bash
python3 scripts/convert_to_pdf.py --check
```

Continue when the returned JSON has `ok: true`. If LibreOffice is missing, explain that the rendering engine is unavailable and ask for permission before installing anything. After explicit approval, use:

```bash
sudo apt update
sudo apt install -y libreoffice fonts-noto-cjk
```

Never upload user documents or use an online conversion service.

### 2. Convert

Run from this skill directory:

```bash
python3 scripts/convert_to_pdf.py "/path/from/user" --json
```

For a user-selected result directory:

```bash
python3 scripts/convert_to_pdf.py "/path/from/user" --output-dir "/result/path" --json
```

Only add `--no-recursive` when explicitly requested. Pass the script, path, and options as separate command arguments in the RPA node so spaces, Chinese characters, and shell metacharacters remain safe.

### 3. Report

Read the returned JSON and state:

- succeeded and failed counts;
- the full result-directory path;
- the full `转换报告.json` path;
- each failed file and its short reason, if any.

Do not claim full success when only part of a batch succeeded.

## Output Guarantees

1. Source files are never modified or deleted.
2. Every run creates a new result directory.
3. Existing result folders receive `(2)`, `(3)`, and later suffixes.
4. Recursive batches retain the relative source-directory layout.
5. A colliding PDF filename receives a numeric suffix and is never overwritten.
6. Every result directory includes a UTF-8 `转换报告.json`.

## Exit Codes

- `0`: all conversions succeeded.
- `2`: one or more conversions failed; inspect the report.
- `3`: no supported documents were found.
- `4`: LibreOffice was not found.

The default per-file timeout is 120 seconds. A failed or timed-out file does not remove originals or previously generated results.

## Dependencies

- openKylin 2.0 or later
- Python 3.8 or later; standard library only
- LibreOffice for document layout and PDF rendering
- Noto CJK fonts recommended for Chinese documents
- Astron Agent native RPA local-command node

See [references/openkylin-setup.md](references/openkylin-setup.md) for deployment and acceptance checks.

## Privacy and License

Processing stays on the local openKylin machine. The skill does not require an account, token, or online conversion service. Code and documentation are licensed under MulanPSL-2.0.
