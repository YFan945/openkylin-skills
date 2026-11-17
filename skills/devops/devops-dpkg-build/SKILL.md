---
name: devops-dpkg-build
description: 在 openKylin 上用 dpkg-buildpackage 对 Debian 源码包做打包预检、dry-run 预演、正式编译，自动保存日志、汇总产物并归类失败原因。当用户提到打 deb 包、dpkg-buildpackage、编译打包、构建 deb、debian 目录检查、打包失败排查、本地编译验证、上传 OKBS 前自测、给项目生成 debian 模板等意图时使用。
version: 1.0.1
---

# dpkg 编译打包（devops-dpkg-build）

## 技能描述

面向 openKylin 开发者的 Debian 打包自动化技能。Agent 通过 `scripts/main.py` 完成以下工作：

1. **预检（check）**：检查 `debian/` 下的 control、changelog、rules、copyright、source/format，补丁 series，debhelper compat，openKylin 版本后缀（`okN`）与系列名（yangtze/nile/huanghe），工具链和**构建依赖**是否满足。
2. **预演（build --dry-run）**：不编译，只展示将执行的 `dpkg-buildpackage` 命令与 `debian/rules` 的执行计划。
3. **构建（build）**：执行 `dpkg-buildpackage -us -uc`，完整日志落盘，成功时列出 `.deb/.changes/.buildinfo` 等产物，失败时自动匹配 17 类常见错误并给出修复建议，生成 Markdown + JSON 报告。
4. **日志分析（analyze）**：对已有构建日志（包括 OKBS 下载的 buildlog）做同样的失败归类。
5. **模板生成（scaffold）**：为还没有 `debian/` 的项目生成最小可用打包模板（不会覆盖已有目录）。

脚本只用 Python 3 标准库 + subprocess 调用系统命令，默认不签名（`-us -uc`），不需要、也不读取任何密钥。

## 使用场景

自然语言触发示例：

- “帮我把 `~/src/kylin-foo` 打成 deb 包”
- “检查一下这个项目的 debian 目录有没有问题”
- “先 dry-run 看看 dpkg-buildpackage 会怎么跑”
- “这个包编译失败了，帮我看看日志 / 分析 build.log”
- “上传 OKBS 之前在本地编一下，确认能过”
- “只打源码包 / 只打 arch all 的包”
- “这个项目还没有 debian 目录，帮我生成一个打包模板”
- “编译时跳过测试再试一次”

不适用：查询 OKBS 线上编译状态（用 `okbs-build-checker`）；同步上游源码与分支管理（用 `community-upstream-patch`）。

## 执行流程

> 脚本路径以技能目录为基准：`SKILL_DIR=<本技能目录>`，命令为 `python3 $SKILL_DIR/scripts/main.py ...`。
> 需要机器可读结果时在子命令后加 `--json`。

### 1. 明确参数

向用户确认（未提供时主动询问或使用默认值）：

| 参数 | 说明 | 默认 |
|------|------|------|
| 源码目录 | 含 `debian/` 的源码树 | 当前目录 |
| 构建模式 | binary / any / all / source / full | binary |
| 是否跳过测试 | 对应 `--nocheck` | 否 |
| 并行数 | `--jobs N`，0 为 CPU 核数 | 0 |

### 2. 环境准备（首次）

```bash
python3 $SKILL_DIR/scripts/main.py check <源码目录>
```

若提示缺少 `dpkg-dev`、`fakeroot`、`debhelper` 等工具，告知用户需要安装：

```bash
sudo apt install dpkg-dev fakeroot debhelper build-essential lintian
```

> 安装属于系统变更，必须先征得用户同意；推荐调用 `linux-apt` 技能（会先模拟、再确认）。

### 3. 预检 debian/ 目录

```bash
python3 $SKILL_DIR/scripts/main.py check <源码目录> [--mode source]
```

- 输出 ✅/⚠️/❌/ℹ️ 逐项结果和修复建议；退出码 `2` 表示有错误。
- **缺少构建依赖**时：把缺失列表告诉用户，经同意后在源码目录执行 `sudo apt build-dep ./`（或用 `linux-apt install <包...>`），然后重新预检。
- 其他 ❌ 项按 `↳ 建议` 修复（如 `chmod +x debian/rules`、删除多余的 `debian/compat`、补 orig tar 包）。修改用户源码前先说明改动内容。

### 4. 预演（dry-run）

```bash
python3 $SKILL_DIR/scripts/main.py build <源码目录> --dry-run
```

展示将执行的命令（如 `dpkg-buildpackage -us -uc -b -j8`）和 `make -n -f debian/rules build` 的执行计划，不产生任何产物。把预演结论简要告诉用户。

### 5. 正式构建

```bash
python3 $SKILL_DIR/scripts/main.py build <源码目录> [--mode binary] [--nocheck] [--jobs 4] [--lintian] [-v]
```

- 预检有错误时脚本自动停止（退出码 2），除非用户明确要求 `--force`。
- 构建产物在**源码目录的上一级**（dpkg-buildpackage 的标准行为）。
- 日志、报告保存在 `~/.local/state/openkylin-skills/devops-dpkg-build/`：
  - `<包名>_<版本>_<模式>_<时间>.log`：完整构建日志
  - `*.report.md` / `*.report.json`：构建总结
- 构建耗时较长（大型包可达数十分钟），可加 `-v` 实时输出；超时默认 7200 秒（`--timeout` 可改）。

### 6. 失败分析与重试

构建失败时脚本已自动输出“可能的失败原因 + 建议 + 错误摘录 + 日志尾部”。Agent 应：

1. 向用户说明**第一个**失败原因（日志中最早出现的）及修复建议；
2. 经同意后修复（安装依赖 / 修改 debian 文件 / 降低并行度 / `--nocheck` 排查）；
3. 重新执行第 3～5 步。

单独分析日志（例如从 OKBS 下载的 buildlog）：

```bash
python3 $SKILL_DIR/scripts/main.py analyze /path/to/buildlog.txt
```

### 7. （可选）生成打包模板

项目还没有 `debian/` 时：

```bash
python3 $SKILL_DIR/scripts/main.py scaffold <源码目录> --name <包名> --version 1.0.0 \
    --series nile --summary "一句话描述" [--native] [--maintainer "姓名 <邮箱>"]
```

生成 `3.0 (quilt)` 格式（版本自动加 `-ok1`）或 `3.0 (native)` 格式的最小模板，之后回到第 3 步。维护者信息默认读 `DEBFULLNAME`/`DEBEMAIL` 或 `git config`。

### 8. 汇报

用简洁中文回复：构建结果（成功/失败）、耗时、产物列表（或失败原因与下一步建议）、报告与日志路径。成功后可建议：用 `lintian` 复查；准备上传时改 changelog 发行版并用 `okbs-build-checker` 跟踪线上编译。

## 依赖技能

- `linux-apt`：安装 dpkg-dev / debhelper 等工具链和缺失的构建依赖（先模拟再确认）。
- `okbs-build-checker`（可选）：本地构建通过、上传后，查询 OKBS 各架构编译状态。
- `community-upstream-patch`（可选）：涉及上游同步、quilt 补丁分支管理时参考。

## 输出产物

1. 终端/对话中的预检结果、构建结论与修复建议。
2. 构建日志：`~/.local/state/openkylin-skills/devops-dpkg-build/<包名>_<版本>_<模式>_<时间>.log`
3. 构建报告：同目录下 `*.report.md`（人读）与 `*.report.json`（机器读，含命令、退出码、耗时、产物、失败分类）。
4. 构建产物（成功时，位于源码上级目录）：`*.deb`、`*.changes`、`*.buildinfo`，source/full 模式还有 `*.dsc`、`*.debian.tar.xz` 等。
5. （scaffold）新生成的 `debian/` 模板目录。

## 注意事项

1. **不签名、不涉及密钥**：始终使用 `-us -uc`。正式签名与上传由维护者在可信环境中手工完成，Agent 不要索取或处理 GPG 私钥、密码。
2. **系统变更需确认**：安装构建依赖、`apt build-dep` 等需要 sudo 的操作，必须先把要安装的内容告诉用户并获得同意。
3. **不随意改源码**：修复 `debian/` 文件或源码前先说明改什么；`scaffold` 遇到已存在的 `debian/` 会拒绝覆盖。
4. **产物位置**：dpkg-buildpackage 把产物写到源码目录的**上一级**，同名旧产物会被覆盖，需要保留时提醒用户先备份。
5. **3.0 (quilt) 格式**：构建源码包需要上级目录有 `<源码名>_<上游版本>.orig.tar.*`；仅本地验证可用默认的 binary 模式。
6. **openKylin 规范**：版本号通常带 `okN` 修订后缀（如 `1.2.0-ok1`），changelog 发行版填写目标系列（如 `nile`、`huanghe`），具体以社区当期要求为准。
7. **dry-run 局限**：`make -n` 仍会展开 `$(shell ...)`，并非 100% 无副作用，但不会执行编译和安装步骤。
8. **资源**：编译大型项目时注意磁盘与内存；出现内存不足请降低 `--jobs`。
9. **许可证**：本技能以 MulanPSL-2.0 发布；`scaffold` 默认在 copyright 中写入 MulanPSL-2.0 占位，务必按项目真实许可证修改。

## 示例

**示例 1：本地编译验证**
- 用户：“把 ~/src/kylin-hello 编个 deb 看看能不能过”
- 执行：`check ~/src/kylin-hello` → `build ~/src/kylin-hello --dry-run` → `build ~/src/kylin-hello`
- 回复：✅ 成功，耗时 12.4s，产物 `~/src/kylin-hello_1.0-ok1_amd64.deb`，报告路径……

**示例 2：缺依赖**
- 预检输出 `❌ 缺少构建依赖：libglib2.0-dev, qtbase5-dev`
- Agent：告知用户 → 同意后 `linux-apt install libglib2.0-dev qtbase5-dev`（或 `sudo apt build-dep ./`）→ 重新构建

**示例 3：分析 OKBS 失败日志**
- 用户：“这个 buildlog 为什么失败”
- 执行：`analyze ~/Downloads/buildlog_amd64.txt` → 回复首个失败原因 `[缺少头文件] fatal error: gio/gio.h` 及建议
