---
name: linux-process-sampling
description: 在 openKylin 或 Linux 上采样指定应用及子进程的资源使用。用户问“这个应用连同子进程用了多少内存”“启动卡住的几秒谁在忙”“线程在等什么”或“设置了 CPU 配额，实际被限流了吗”时使用。
---

# Linux 进程树资源采样

## 技能描述

从目标 Linux 实例的 procfs 和 cgroup v2 读取进程、线程和资源组数据。以用户指定的 PID 为起点，给出内存小计、复现期间的活动或限流计数。

## 使用场景

| 用户想知道什么 | 选用的采样方式 |
|---|---|
| 应用及它启动的子进程一共占多少物理内存 | `group` 按 PSS 分摊共享页，统计可读成员 |
| 应用启动时卡了几秒，父进程和子进程各在做什么 | `capture` 在同一时间线上记录主线程等待位置和各成员的 CPU、存储 I/O、RSS 变化 |
| 窗口不响应时，哪些线程在等待 | `wait` 按线程、状态和内核等待位置统计命中次数 |
| 后台任务明明有 CPU 配额，运行慢是否与限流有关 | `limits.py` 比较目标资源组及可见祖先的配置和计数增量 |

## 执行流程

在运行目标应用的 Linux 实例中确认 PID。用户只给出名称时，可用 `ps -eo pid,ppid,user,lstart,comm` 定位；有多个候选时先确认目标。按问题选择下列内置采样命令，将 `PID` 替换为实际编号。从其他目录执行时，使用已安装技能中 `scripts/` 的绝对路径。

| 采样命令 | 如何读结果 |
|---|---|
| `python3 scripts/observe.py group PID` | 报告 `pss_measured_kib`、可读成员数 `pss_readable` 和初始成员数 `initial_count`。以 `members` 说明主要占用者。同名的独立进程单列。树发生变化或有成员不可读时，标明这是可见部分的小计。 |
| `python3 scripts/observe.py capture --pid PID --seconds 6 --interval 0.2` | 收到 `ready` 后复现操作。对齐相邻的 `t`、`scope_root` 和子进程的活动记录。指出哪个区间、哪个 PID 的指标变化了多少。CPU 100% 约相当于一个逻辑核。 |
| `python3 scripts/observe.py wait PID --samples 6 --interval 0.3` | 按 TID 报告 `state`、`wchan` 和 `observations`。同一线程可以有多行。六个采样点之间有五个间隔，短暂运行可能落在间隔内。 |
| `python3 -B scripts/limits.py PID --seconds 2` | 在 `levels` 中找到有限的 `cpu.max`，按配额除以周期换算核数。用同层 `cpu.stat.delta` 中的 `nr_throttled`、`throttled_usec` 判断窗口内是否出现限流，并用 `usage_usec` 对照实际用量。只读到有限配额时，只能报告配置。 |

## 依赖技能

可独立使用。需要 Linux procfs 和 Python 3.9 或更高版本，仅使用标准库。PSS 需要有权读取目标的 `smaps_rollup`。配额采样还需要可见的 cgroup v2 挂载及相应控制器。

## 输出产物

结果写入标准输出。`group` 和 `limits.py` 各输出一个 JSON 对象，`wait` 输出 JSON 数组，`capture` 每行输出一个 JSON 对象。退出码非零时读取 `error.code` 和 `error.message`；若 `capture` 在采样途中失败，已输出的行只覆盖失败前的窗口。字段和退出码见 [接口文档](README.md)。回答中给出目标、采样范围、单位及支持判断的字段。用户要求核实技能调用时，附实际执行的命令和对应的原始输出片段。

## 注意事项

- PSS 已按比例计入共享驻留页。换出量另计；cgroup 的 `memory.current` 还包含缓存等组内计费项目。
- I/O 的字节增量属于两个采样点之间的区间。一个区间出现写入不能确定系统调用次数或写盘等待时间。父进程回收子进程时可能继承其计数，相同增量不要重复累计。
- 时间线仅列活动排名靠前的成员。短命进程可能完全落在采样间隙内。线程的 `wchan` 为 `0` 或 `?` 时，等待位置未能确定。单凭 futex 符号也无法识别等待对象。
- 资源组计数可能包含其他任务，尤其是祖先组。报告中区分目标进程、进程树和资源组。字段不可读或目标身份变化时，说明缺失项或重新采样，保留实际错误信息。
