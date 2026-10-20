---
name: office-batch-to-pdf
description: 在 openKylin 上将 Word、PowerPoint、Excel 及 OpenDocument 办公文件转换为 PDF。适用于单文件转换、指定文件夹递归批量转换、保留原文件并把结果集中到新文件夹的场景。
version: 1.0.0
license: MulanPSL-2.0
x-astron-category: office-automation
x-astron-min-version: "1.0"
---

# 办公文档批量转 PDF

通过 Astron Agent 原生 RPA 本地命令节点调用随技能提供的 Python 脚本，在 openKylin 上批量转换办公文档。脚本负责发现文件、创建结果目录、避免覆盖和汇总结果；LibreOffice 负责在后台渲染 PDF。

## 使用场景

- 将一个 DOC、DOCX、PPT、PPTX、XLS 或 XLSX 文件转换为 PDF
- 将整个文件夹及其子文件夹中的办公文档批量转换为 PDF
- 转换 ODT、ODP、ODS、RTF 等开放或常见文档格式
- 保留全部原文件，将转换结果集中保存并生成处理报告

## 输入

必须从用户指令中取得以下信息：

- `source`：一个本地文档路径或文件夹路径

可选信息：

- `output-dir`：用户指定的结果文件夹；未指定时使用源文件旁的 `PDF转换结果`
- 是否递归：默认处理所有子文件夹；仅当用户明确要求时才关闭

如果用户没有给出路径，先请用户提供路径，不要猜测或扫描无关目录。

## 支持的输入格式

| 类别 | 格式 |
|---|---|
| 文字文档 | `.doc`、`.docx`、`.odt`、`.rtf` |
| 演示文稿 | `.ppt`、`.pptx`、`.odp` |
| 电子表格 | `.xls`、`.xlsx`、`.ods` |

所有格式的目标均为 PDF。密码保护、损坏或 LibreOffice 无法读取的文件会被记录为失败，不影响其余文件继续处理。

## 执行流程

### 1. 确认输入

确认路径确实指向用户要求处理的文件或文件夹。默认递归处理子文件夹，并保留原来的相对目录结构。

### 2. 检查环境

使用 Astron Agent 原生 RPA 的本地命令执行能力，在技能目录中运行：

```bash
python3 scripts/convert_to_pdf.py --check
```

返回的 JSON 中 `ok` 为 `true` 时继续。

如果未找到 LibreOffice，说明转换引擎尚未安装，并询问用户是否允许安装。获得明确同意后，才可以执行：

```bash
sudo apt update
sudo apt install -y libreoffice fonts-noto-cjk
```

不要静默安装软件，不要上传用户文档，不要调用在线转换网站。

### 3. 执行转换

在技能目录中运行以下命令，并将用户路径作为一个独立参数传入：

```bash
python3 scripts/convert_to_pdf.py "/用户提供的路径" --json
```

用户指定结果文件夹时：

```bash
python3 scripts/convert_to_pdf.py "/用户提供的路径" --output-dir "/结果文件夹" --json
```

只有用户明确要求不处理子文件夹时才添加 `--no-recursive`。

不要用字符串拼接出一整条未经引用的命令；RPA 节点应将脚本、路径和选项作为独立参数传递，避免空格、中文或特殊字符导致路径解析错误。

### 4. 返回结果

读取脚本输出 JSON，并告诉用户：

- 成功数量和失败数量
- 新结果文件夹的完整路径
- `转换报告.json` 的完整路径
- 若有失败，列出失败文件及简短原因

转换部分成功时，不要笼统地说“全部完成”。应准确报告成功与失败数量。

## 输出规则

1. 永远保留原文件。
2. 每次运行创建一个新的结果文件夹。
3. 默认结果文件夹为源路径旁的 `PDF转换结果`；已存在时依次使用 `PDF转换结果 (2)`、`PDF转换结果 (3)`。
4. 批量转换时保持源文件夹的相对目录结构。
5. 同一结果目录内出现同名 PDF 时，自动追加 `(2)`、`(3)`，绝不覆盖。
6. 结果目录中生成 UTF-8 编码的 `转换报告.json`。

## 异常处理

- 返回码 `0`：全部成功。
- 返回码 `2`：部分或全部文档转换失败；读取报告后准确说明。
- 返回码 `3`：没有找到受支持的文档。
- 返回码 `4`：没有找到 LibreOffice。
- 单个文件默认最多转换 120 秒，超时文件记为失败并继续处理其他文件。
- 转换失败时保留源文件和已经成功生成的 PDF，不删除用户数据。

## 依赖

- openKylin 2.0 或更高版本
- Python 3.8 或更高版本，仅使用标准库
- LibreOffice，提供实际文档排版与 PDF 渲染能力
- 推荐安装 Noto CJK 字体，降低中文字体缺失风险
- Astron Agent 原生 RPA 本地命令执行节点，用于调用脚本并读取 JSON 结果

部署与人工验收步骤见 [references/openkylin-setup.md](references/openkylin-setup.md)。

## 隐私与安全

- 转换完全在 openKylin 本机完成。
- 不读取指定路径之外的文件。
- 不上传文档，不需要账号、Token 或网络转换服务。
- 不覆盖源文件和既有结果。
- 安装系统依赖前必须取得用户同意。

## 许可证

本技能的脚本和文档采用 MulanPSL-2.0（木兰宽松许可证第 2 版）。
