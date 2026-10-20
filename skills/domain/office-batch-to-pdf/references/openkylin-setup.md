# openKylin 部署与验收指南

本文面向第一次使用 openKylin 虚拟机的参赛者。所有命令都在 openKylin 的“终端”应用中运行。

## 一、确认系统信息

打开终端，依次运行：

```bash
cat /etc/os-release
uname -m
python3 --version
```

在参赛记录中保存以下信息：

- openKylin 版本，要求 2.0 或更高；
- 架构，例如 `x86_64`、`aarch64`、`riscv64` 或 `loongarch64`；
- Python 版本，建议 3.8 或更高。

## 二、检查转换依赖

进入本技能目录后运行：

```bash
python3 scripts/convert_to_pdf.py --check
```

如果返回 `"ok": true`，无需安装其他 Python 库。

如果提示没有找到 LibreOffice，在确认允许安装后运行：

```bash
sudo apt update
sudo apt install -y libreoffice fonts-noto-cjk
```

安装完成后再次执行环境检查。`fonts-noto-cjk` 用于改善中文文档的字体兼容性。

## 三、准备验收样本

建议建立一个 `文档转换测试` 文件夹，至少放入：

1. 一个包含中文、表格和图片的 DOCX；
2. 一个包含中文、图片和多页内容的 PPTX；
3. 一个设置了打印区域和分页的 XLSX；
4. 一个子文件夹，并在其中放置 ODT、ODP 或 ODS 样本；
5. 两个文件名相同但扩展名不同的文档，用于验证自动改名。

不要使用包含个人隐私或真实敏感信息的材料作为公开演示样本。

## 四、运行自动测试

技能脚本不依赖第三方 Python 包。运行随附测试：

```bash
python3 -m unittest discover -s tests -v
```

然后进行真实批量转换：

```bash
python3 scripts/convert_to_pdf.py "$HOME/文档转换测试" --json
```

检查以下结果：

- 原文件仍然存在且未被修改；
- 新建了 `PDF转换结果` 文件夹；
- 子文件夹结构得到保留；
- 所有可转换文件都有对应 PDF；
- 同名文件没有互相覆盖；
- 结果目录包含 `转换报告.json`；
- PDF 中的中文、表格、图片和分页可正常查看。

再次运行相同命令，应创建 `PDF转换结果 (2)`，不能覆盖第一次结果。

## 五、接入 Astron Agent 原生 RPA

在 Astron Agent 中建立一个本地工作流，使 RPA 节点完成以下顺序：

1. 从对话中取得用户指定的文件或文件夹路径；
2. 调用 `python3 scripts/convert_to_pdf.py --check`；
3. 环境正常时调用转换命令，并添加 `--json`；
4. 读取 JSON 的 `summary`、`output_directory`、`report_file` 和失败明细；
5. 将准确结果回复给用户。

录制演示时应展示：自然语言请求、RPA 工作流运行、结果文件夹、生成的 PDF 和转换报告。不要在录屏或截图中出现密码、Token、真实姓名、私有地址等敏感信息。

## 六、SkillHub 发布前检查

技能包根目录必须直接包含 `SKILL.md`，不能在压缩包中再多套一层无关目录。确认至少包含：

```text
office-batch-to-pdf/
├── SKILL.md
├── SKILL.en.md
├── config.json
├── LICENSE.txt
├── scripts/
│   └── convert_to_pdf.py
├── tests/
│   └── test_convert_to_pdf.py
└── references/
    └── openkylin-setup.md
```

发布前检查：

- `SKILL.md` 的名称与目录名均为 `office-batch-to-pdf`；
- 包中没有真实 Token、账号、私有地址或测试文档；
- 所有代码采用 MulanPSL-2.0；
- 已记录 openKylin、Astron Agent、SkillHub 与 LibreOffice 的实际版本；
- 已准备运行截图或录屏。

## 七、提交 openKylin-skills

在官方仓库中将整个技能目录放到：

```text
skills/domain/office-batch-to-pdf/
```

同时在 `skills/domain/README.md` 的技能表中加入：

```markdown
| `office-batch-to-pdf` | Word、演示文稿和电子表格批量转 PDF | ✅ 已完成 |
```

并在仓库根目录 `README.md` 的技能索引中加入对应条目。PR 标题建议：

```text
[Hack-Astron x openKylin #1] office-batch-to-pdf + 多格式办公文档本地批量转 PDF
```

PR 描述需要填写实际测试得到的 openKylin、Astron Agent、SkillHub、LibreOffice 版本和 CPU 架构，并附上演示截图或录屏。不要填写尚未实测的版本，也不要伪造测试结果。
