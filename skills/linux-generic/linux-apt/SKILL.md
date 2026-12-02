---
name: linux-apt
description: 在 openKylin（及 Debian/Ubuntu 等 apt 系统）上安全地搜索、查看、安装、卸载、升级软件包，清理无用依赖与缓存，列出可升级/安全更新，并做 apt 健康巡检（刷新索引、可升级数、依赖损坏、磁盘空间预警）。所有变更先模拟、展示计划、经用户确认后才执行。当用户提到装软件、安装 xxx、卸载 xxx、搜一下有没有 xxx 包、apt、升级系统、有哪些更新、清理无用包、apt autoremove、系统更新检查、软件源报错、磁盘快满了等意图时使用。
version: 1.0.1
---

# apt 包管理（linux-apt）

## 技能描述

对 apt 的一层“安全封装”，让 AI Agent 能可靠、可审计地管理 openKylin 软件包：

- **只读查询**（无需 root）：`search` 搜索并标注已安装、`show` 查看版本与来源、`list-upgradable` 列出可升级（🔒 标注安全更新）、`simulate` 模拟任意变更。
- **变更操作**（需 sudo）：`update`、`install`、`remove`、`upgrade`、`autoremove`、`clean`。统一流程：**模拟 → 展示计划 → 确认 → 执行 → 记录历史**。
- **安全护栏**：非交互环境未加 `--yes` 时只输出计划并以退出码 `4` 停下；计划中若要删除 `apt`、`dpkg`、`systemd`、`openkylin-*`、UKUI 会话等受保护包则直接拒绝（退出码 `5`）；从不使用 `--allow-unauthenticated` 等绕过签名的参数；保留用户修改过的配置文件（`--force-confold`）。
- **健康巡检**（`health`）：刷新索引、索引时效、软件源（是否混用第三方源）、可升级与安全更新数、`dpkg --audit`、`apt-get check`、hold 包、可清理依赖、磁盘空间（`/`、`/var`、`/boot`、`/tmp`）、下载缓存、是否需要重启，输出 Markdown 报告。
- **错误解释**：自动识别锁占用、找不到包、dpkg 中断、依赖冲突、网络/源不可达、签名错误、校验和不匹配、磁盘不足、需要 sudo 密码等，给出中文建议。

脚本：`scripts/main.py`（仅 Python 3 标准库 + subprocess），不读取、不保存任何密码或密钥。

## 使用场景

自然语言触发示例：

- “搜一下有没有 vlc / 有没有 Python 的 pip 包”
- “帮我装一下 git 和 vim”
- “把 xxx 卸载掉（连配置一起删）”
- “系统有哪些可以更新的？有安全更新吗？”
- “帮我把系统升级一下”
- “清理一下没用的包 / apt 缓存”
- “检查一下系统包管理有没有问题”“做个 apt 健康巡检”
- “apt 报错 Could not get lock / NO_PUBKEY 是怎么回事”
- 被 `devops-dpkg-build` 调用安装构建依赖

不适用：dnf/yum 系统（用 `linux-dnf`）；软件商店 / Flatpak / Snap 应用；编辑软件源地址（需用户手动确认）。

## 执行流程

> `SKILL_DIR=<本技能目录>`，命令为 `python3 $SKILL_DIR/scripts/main.py <子命令> ...`。
> 需要结构化结果时在子命令后加 `--json`。

### 1. 判断意图并选择子命令

| 用户意图 | 子命令 | 需要确认 |
|----------|--------|----------|
| 找软件 | `search <关键词> [--names-only] [--limit N]` | 否 |
| 看某个包 | `show <包名>` | 否 |
| 有什么更新 | `list-upgradable` | 否 |
| 刷新软件源 | `update` | 否（低风险，但需 sudo） |
| 安装 | `install <包...> [--no-recommends]` | **是** |
| 卸载 | `remove <包...> [--purge]` | **是** |
| 升级 | `upgrade [--full]` | **是** |
| 清理依赖 | `autoremove [--purge]` | **是** |
| 清理缓存 | `clean` | **是** |
| 巡检 | `health [--no-update] [--report 路径]` | 否 |

包名不确定时，先 `search` 再 `show` 确认准确包名，不要猜。

### 2. 变更操作的标准三步（install / remove / upgrade / autoremove / clean）

**第一步：生成计划（不加 --yes）**

```bash
python3 $SKILL_DIR/scripts/main.py install git vim
```

脚本先执行 `apt-get -s` 模拟，打印“新安装 / 升级 / ⚠️ 删除”清单。在 Agent 这类非交互环境中会停在这里并返回退出码 `4`（需要确认）。也可以显式用 `--dry-run` 只看计划。

**第二步：向用户转述计划并请求确认**

用一两句话说明将安装/升级/删除哪些包、数量；**如有删除项必须单独点名**。等待用户明确同意。

**第三步：用户同意后带 --yes 执行**

```bash
python3 $SKILL_DIR/scripts/main.py install git vim --yes
```

- 非 root 时脚本自动使用 `sudo -n`（不会卡在密码提示）。若返回“需要 sudo 密码”，请用户在终端自行执行脚本打印的命令，**不要向用户索要密码**。
- 结果写入历史：`~/.local/state/openkylin-skills/linux-apt/history.jsonl`。

若返回退出码 `5`（要删除受保护关键包），向用户解释风险；**只有**在用户明确知晓并坚持时，才可加 `--allow-protected --yes`。

### 3. 升级系统

1. `list-upgradable` 先看有多少可升级、几个安全更新；
2. `upgrade --dry-run`（保守升级，不删包）展示计划；需要处理依赖变化时才用 `upgrade --full --dry-run`，并强调可能删除包；
3. 用户确认后 `upgrade --yes`（或 `upgrade --full --yes`）；
4. 完成后若巡检提示“需要重启”，告知用户。

### 4. 健康巡检

```bash
python3 $SKILL_DIR/scripts/main.py health --report ~/apt-health-$(date +%Y%m%d).md
```

- 有免密 sudo 时先 `apt update`；否则跳过并提示“基于本地缓存”。不想刷新时加 `--no-update`。
- 退出码：`0` 健康，`1` 需关注，`2` 严重。
- 向用户汇报：总体状态、可升级数/安全更新数、❌ 与 ⚠️ 项及建议。修复类操作（`dpkg --configure -a`、upgrade、autoremove、clean）仍按第 2 步先确认再执行。

### 5. 报错处理

脚本会把 apt 输出匹配到常见错误并给出建议（`↳ [分类] 建议`）。典型处理：

| 报错 | 处理 |
|------|------|
| Could not get lock | 等待软件商店/自动更新结束后重试，**不要删除锁文件** |
| Unable to locate package | 先 `update`，再 `search` 确认包名 |
| dpkg was interrupted | 经确认后 `sudo dpkg --configure -a` |
| Unmet dependencies | `simulate fix` 查看 `apt-get -f install` 方案，检查第三方源 |
| NO_PUBKEY / 未签名 | 补官方公钥，**禁止**用 trusted=yes 绕过 |
| No space left | `health` 查看磁盘 → `autoremove` / `clean` |

### 6. 汇报

用简洁中文回复执行了什么、结果如何、变更了哪些包；失败时给出原因和下一步建议。

## 依赖技能

- 无强制依赖，可独立使用。
- `devops-dpkg-build`：打包时调用本技能安装 dpkg-dev、debhelper 与缺失构建依赖。
- `linux-disk-usage`：磁盘告警时可进一步查询容量和 inode，定位大目录与文件。

## 输出产物

1. 对话中的查询结果、变更计划、执行结论（`--json` 时为结构化 JSON）。
2. 健康巡检 Markdown 报告（`health --report <路径>`）。
3. 操作历史：`~/.local/state/openkylin-skills/linux-apt/history.jsonl`（每次变更一行，含命令、退出码、时间）。

## 注意事项

1. **先确认后执行**：所有改变系统的操作都必须先展示计划并获得用户明确同意，才能加 `--yes`。“帮我装 xxx” 只表示意图，计划里出现额外删除或大量依赖时仍需再次确认。
2. **不处理密码**：不向用户索取 sudo 密码，不把密码写进命令或文件；无免密 sudo 时让用户在终端自行执行。
3. **不绕过签名**：禁止 `--allow-unauthenticated`、`--allow-insecure-repositories`、`[trusted=yes]`。
4. **受保护包**：可在 `config.json` 的 `protected_packages` 中维护（支持通配符）。
5. **慎用 full-upgrade**：可能删除包；openKylin 跨大版本升级应使用官方升级工具，不要用本技能硬升。
6. **第三方源**：openKylin 上混用 Debian/Ubuntu 源易造成依赖冲突，巡检发现时提醒用户。
7. **并发**：软件商店、自动更新运行时会占用 dpkg 锁，遇到锁占用应等待而不是强制解锁。
8. **适用范围**：仅 apt 系发行版；检测不到 `apt-get` 时脚本直接退出（退出码 3）。
9. **许可证**：MulanPSL-2.0。

## 示例

**示例 1：安装**
- 用户：“帮我装一下 git”
- Agent：`install git` → 计划“新安装 3：git、git-man、liberror-perl”，退出码 4 → 转述并询问 → 用户“装吧” → `install git --yes` → “✅ 已安装 git 2.x”

**示例 2：巡检**
- 用户：“检查下系统更新和磁盘”
- Agent：`health --report ~/apt-health.md` → “⚠️ 需关注：可升级 23 个（安全更新 4 个）；/boot 剩余 9%。建议先 `upgrade --dry-run` 查看计划……”

**示例 3：清理**
- 用户：“清理一下没用的包”
- Agent：`autoremove --dry-run` → 列出 5 个将删除的包 → 用户确认 → `autoremove --yes`
