# Linux 进程树资源采样

中文 | [English](README.en.md)

读取目标 Linux 实例的 procfs 和 cgroup v2，观察进程树内存、进程活动、线程等待和资源组限流。脚本仅使用 Python 3.9 及以上版本的标准库，以调用者的现有权限读取数据。

## 命令行

在技能目录执行。将 `PID` 替换为目标进程号。从其他目录执行时，传入脚本的绝对路径。

| 命令 | 参数 |
|---|---|
| `python3 scripts/observe.py group PID` | `PID` 为进程树根进程。读取 PSS 需要当前用户有权访问成员的 `smaps_rollup`。 |
| `python3 scripts/observe.py capture --pid PID --seconds 6 --interval 0.2` | `--pid` 指定根进程，省略时采样可见进程。`--seconds` 默认 10 秒，`--interval` 默认 1 秒，`--top` 默认每项 5 条。 |
| `python3 scripts/observe.py wait PID --samples 6 --interval 0.3` | `--samples` 默认 5 次，`--interval` 默认 0.5 秒。 |
| `python3 scripts/limits.py PID --seconds 2` | `--seconds` 默认 2 秒。需要可见的 cgroup v2 挂载及相关控制器。 |

进程号、条目上限、采样次数均须为正整数。时间参数使用正的有限秒数。

## 成功输出

| 模式 | 标准输出 | 字段 |
|---|---|---|
| `group` | 一个 JSON 对象 | `root` 为根 PID，`scope` 为统计范围。`initial_count` 为初始成员数，`same_tree_at_end` 表示初末成员身份及父子关系一致。`members` 逐项给出 `pid`、`parent`、`start`（启动时钟滴答）、`name`、`rss_kib` 和 `pss_kib`。`pss_readable` 为 PSS 可读成员数，`pss_measured_kib` 为可读成员的 PSS 小计。全部不可读时小计为 `null`。 |
| `capture` | 每行一个 JSON 对象 | 首行 `event=ready` 表示基线已采集，带 `scope`、`baseline_count` 和 I/O 计数说明。后续 `t` 为基线后的秒数，`scope_root` 为根进程的 `pid`、`state`、`wchan`（未指定 PID 时为 `null`）。`observed_enter`、`observed_leave` 列出相邻采样点看到的成员变化。`visible` 为可见进程数，`io_readable` 为可读到 `read_bytes` 的进程数。 |
| `wait` | 一个 JSON 数组 | 每条记录包含 `tid`、`start`、`name`、`state`、`wchan` 和 `observations`。线程状态或等待位置变化时，同一 TID 可有多条记录。`wchan` 为 `?` 或 `0` 时等待位置未确定。 |
| `limits.py` | 一个 JSON 对象 | `pid` 为目标 PID，`seconds` 为计数采样时长，`levels` 按路径列出目标资源组到可见挂载根的各层。`cpu.max`、`cpu.weight`、`memory.max`、`memory.high` 为配置文本，读不到时为 `null`。`cpu.stat.delta` 和 `memory.events.delta` 只包含前后均已读取的计数。 |

`capture` 的 `cpu`、`reads`、`writes`、`memory` 分别按相邻采样点的 CPU 百分比、存储读写字节增量、RSS KiB 增量的绝对值排序。每条活动记录包含 `pid`、`name`、`cpu_pct`、`read_bytes`、`write_bytes` 和 `rss_delta_kib`，不可读取的 I/O 增量为 `null`。CPU 100% 约对应一个逻辑核。父进程回收子进程时可能继承其 I/O 计数，汇总时应避免重复相加。

`limits.py` 中 `cpu.max` 的配额和周期均为微秒。有限配额除以周期可以换算为逻辑核数。用同层 `nr_throttled` 和 `throttled_usec` 的增量核对采样期是否限流。祖先组计数可能包含同组其他进程。

## 退出码与错误

退出码 `0` 表示采样成功。以 `--help` 调用时打印文本帮助并退出 `0`。退出码 `1` 表示环境或采样错误，`2` 表示参数错误。错误写入标准输出，结构如下。

```json
{"status":"error","error":{"code":"target_unavailable","message":"target exited or is unreadable"}}
```

| `error.code` | 含义 |
|---|---|
| `invalid_arguments` | 参数缺失、格式错误、数值越界或时长超出平台限制。 |
| `unsupported_platform` | 当前环境不是 Linux。 |
| `procfs_unavailable` | 当前环境缺少可用的 `/proc/self/stat`。 |
| `target_unavailable` | 目标不存在、已退出或无法取得目标记录。 |
| `target_changed` | 采样中发现 PID 对应的进程身份或资源组发生变化。 |
| `cgroup_unavailable` | 目标缺少可见的 cgroup v2 路径或相应挂载。 |
| `read_failed` | 读取必要的系统文件失败。 |
| `invalid_system_data` | 必需的系统数据格式异常。 |

`capture` 如果中途失败，最后一行是错误对象，之前的行仍可作为部分时间线。调用方应同时检查退出码和最后一行。

## 回归测试

在技能目录执行 `python3 -B -m unittest discover -s tests -v`。测试包括构造 procfs/cgroup v2 文件树的用例，以及在 Linux 上用真实进程和系统文件运行 CLI 的冒烟用例。安装后复跑和环境记录见 [验证记录](references/testing.md)。
