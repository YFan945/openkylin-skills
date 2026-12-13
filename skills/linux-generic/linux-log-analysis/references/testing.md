# 日志分析测试与验收

在 openKylin 仓库根目录运行 `python3 -B scripts/smoke-linux-log-disk.py`。脚本运行两套测试，使用 `install.sh --offline` 安装到临时的 KylinBot 技能目录，再从技能目录之外调用脚本。运行账号需要读取系统 journal 的权限。登录日志为空时，结构化的 `empty` 是合法结果。真实 journal 用例跳过时，整体验收失败。

- 正常场景检查真实的登录 journal 和合成 syslog。后者应返回 `events.storage_io_error=1`。
- 故障场景传入不存在的临时日志路径，预期退出码为 1 且 JSON 返回 `file_missing`。自动测试另覆盖文件在取样期间截断的 `file_changed`。
- 记录虚拟机的发行版、内核、systemd 和 Python 版本，以及测试总数、退出码和脱敏 JSON 摘要。

## 验证记录

2026-12-13，VirtualBox 从 `openKylin-Desktop-V3.0-SP1-20261110-x86_64.iso` 启动 Live 桌面。镜像构建号为 20261110-21:13，系统自报 openKylin 3.0，内核 7.0.0-4-generic x86_64，systemd 259 (259.5-ok1.5)，Python 3.12.2。普通用户从只读测试光盘执行冒烟脚本，离线安装后在临时工作目录调用，最终退出码 0。

日志套件 23 项全部通过（1.521 秒），包含真实 journal 登录、内核与服务过滤。跨目录运行 `journal --scope login --limit 5` 返回 `{"status":"ok","scanned":5}`。合成内核 syslog 命中 `storage_io_error` 1 次。缺失文件返回 `file_missing`，退出码 1。

同日另在 openKylin 3.0 Server 虚拟机（7.0.0-3-generic）交叉验证。普通账号查询系统 journal 返回 `permission_denied`，使用 `systemd-journal` 组权限后两套测试共 46 项通过。

## KylinBot 工具调用

SP1 Live 环境的 KylinBot 0.7.5（0.7.5-ok1.10）只扫描技能根目录的直接子目录。执行离线安装后，在 `~/.kylinbot/workspace/skills` 下运行 `ln -s linux-generic/linux-log-analysis .`，将 `linux-log-analysis` 加入配置的 `[skills].enabled_skills`。执行 `kylin-bot skills list` 已显示该技能 v0.1.0。

在临时测试环境将 `runtime_trace_mode` 设为 `"full"`，从 `/tmp` 运行以下命令。

```bash
kylin-bot agent -m 'Summarize system login events from the last 30 minutes'
```

本次退出码为 1，默认提供方报告 `OpenRouter API key not set`。工作区 `state/runtime-trace.jsonl` 中本次仅有 `llm_request`、`llm_stream_fallback`、`llm_response`。模型尚未发起工具调用，自动选用及结果解读待配置可用模型后验证。

在测试配置中安装并启用 `linux-log-analysis`，打开工具调用记录。从技能目录之外询问“检查过去 30 分钟的系统登录日志，汇总登录失败和会话打开或关闭次数”。在工具记录中核对 CLI 的实际路径和参数，应从已安装技能调用 `scripts/log_analysis.py journal --scope login`。核对回答与工具 JSON 的 `status`、`scanned` 和 `events` 一致。记录 Agent 版本、脱敏命令及统计字段。
