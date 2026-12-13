# Linux 日志分析

中文 | [English](README.en.md)

面向 openKylin/Linux 日常故障排查。以当前账号读取 systemd journal 或 syslog 文本，聚合级别和常见事件，返回供 Agent 解读的 JSON。入口使用 Python 3.8 及以上版本，依赖标准库。实时 journal 模式需要 systemd 236 及以上版本的 `journalctl`。

## 接口

从本目录运行以下命令。

```bash
python3 scripts/log_analysis.py journal --minutes 30 --unit ssh.service
python3 scripts/log_analysis.py journal --scope login --minutes 120
python3 scripts/log_analysis.py journal --scope kernel --priority warning
python3 scripts/log_analysis.py syslog --scope login
python3 scripts/log_analysis.py syslog --file /path/to/syslog --limit 100
```

| 参数 | 模式 | 取值 |
| --- | --- | --- |
| `--scope` | 两种 | `system`（默认）、`kernel`、`login` |
| `--limit` | 两种 | 最多保留的最新匹配记录，1–1000，默认 200 |
| `--minutes` | journal | 相对当前时间的分钟数，1–10080，默认 60 |
| `--unit` | journal | 精确的 `.service` 名称。接受 ASCII 字母、数字及 `@_.:-`，首字符为字母或数字。 |
| `--priority` | journal | `emerg`、`alert`、`crit`、`err`、`warning`、`notice`、`info`、`debug`。包含所选级别及更严重级别。省略时读取所有级别。 |
| `--file` | syslog | 用户指定的本地普通文本日志。按范围默认读取 `/var/log/syslog`、`/var/log/kern.log` 或 `/var/log/auth.log`。 |

journal 读取当前账号可访问的系统日志。内核范围使用 `_TRANSPORT=kernel`，登录范围筛选 SSH、PAM 相关登录程序及会话管理器来源。查询超时为 15 秒。syslog 仅读取当前文件末尾约 1 MiB，按文件顺序取样，支持常见的传统 syslog 和 rsyslog ISO 时间戳文本。传统时间戳保留原有月、日和时刻，不推断年份和时区。缺少 PRI 时的级别为 `unknown`。未识别的行在 system 范围仍可参与常见故障文本匹配。轮转归档和压缩文件需另行准备为普通文本。

## JSON 与退出状态

| 字段 | 含义 |
| --- | --- |
| `status` | `ok` 有有效记录、`empty` 样本无有效记录、`error` 执行失败 |
| `source`、`scope`、`limit` | 成功时返回来源、范围和记录上限。journal 附带 `minutes` 和 `priority_filter`。 |
| `scanned`、`priorities`、`events` | 有效记录数、级别计数、事件计数。每条记录最多归入一种事件。 |
| `record_limited`、`byte_limited` | 是否有匹配记录因条数上限被省去，以及 syslog 是否只读取了末尾字节。 |
| `missing_messages`、`warnings` | 无可分类消息的记录数，以及采集诊断。跳过无效 journal 行时另有 `malformed_records`。 |
| `evidence` | 最近最多 20 条分类事件，按读取顺序给出 `event`、`priority`、`timestamp`（journal 为 UTC）和 syslog 的零基文件字节偏移 `byte_offset`。无法解析时间戳时为 `null`。 |
| `error` | 失败时的稳定错误码。 |

识别的事件包括 `login_failed`、`login_accepted`、`session_opened`、`session_closed`、`out_of_memory`、`storage_io_error`、`disk_full`、`process_crash`、`service_failure`。其余有明确级别的严重事件落入 `error` 或 `warning`。分类基于已知日志文本及标准级别，适合统计和定位线索。

退出码 0 表示成功，包含 `empty`。退出码 2 返回 `invalid_arguments`。退出码 1 返回采集或解析错误，包括 `journalctl_missing`、`journal_unavailable`、`permission_denied`、`journal_timeout`、`journal_failed`、`invalid_journal_output`、`file_missing`、`unsupported_file`、`file_changed`、`file_read_failed`。收到 `file_changed` 可对同一来源再采样一次。出现 `journal_diagnostics_present` 或无匹配时，需结合账号权限和日志保留期判断覆盖情况。

## Agent 调用示例

用户询问“过去两小时 SSH 登录失败了多少次？”。本机确认 SSH 对应 `ssh.service` 时，Agent 执行 `python3 scripts/log_analysis.py journal --scope login --minutes 120 --unit ssh.service`，依据 `events.login_failed` 报告样本中匹配规则的失败日志数，并列出相关的证据时间。若 `record_limited` 为真，说明结果受条数上限约束。journal 不可用时，在授权范围内读取相应 syslog，并说明文件末尾的样本能支持哪些结论。

## 权限和数据范围

脚本以当前账号读取本地日志，无网络请求、持久化输出、自动提权或系统修改。JSON 只返回固定分类、计数、时间和位置，避免将用户名、IP、主机名、凭据和日志正文传给 Agent。运行方需要确保显式文件是用户授权分析的日志，并在披露原始记录或对外共享摘要之前获得明确授权。

## 测试

```bash
python3 -m unittest discover -s tests -v
```

测试覆盖 syslog 事件分类和读取期间截断。Linux 集成测试调用真实 `journalctl`，检查登录标识符、内核传输字段和 unit 过滤。复跑安装后验收与核对 Agent 工具调用见 [测试与验收](references/testing.md)。

systemd 参数与 JSON 编码参见 [journalctl 手册](https://www.freedesktop.org/software/systemd/man/latest/journalctl.html)及 [systemd 时间语法](https://www.freedesktop.org/software/systemd/man/latest/systemd.time.html)。
