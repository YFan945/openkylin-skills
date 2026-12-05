# Linux 进程树资源采样验证记录

## 2026-12-05 回归结果

| 环境 | 验证项 | 结果 |
|---|---|---|
| Windows，Python 3.11 | 13 项文件树和 CLI 契约测试 | 全部通过。4 项 Linux 冒烟测试按环境跳过。 |
| Windows，Python 3.11 | 直接运行 `observe.py group` 和 `limits.py` | 两条命令均退出 `1`，标准输出包含单个 JSON 错误对象，错误码为 `unsupported_platform`。 |
| Ubuntu 24.04.1 LTS，WSL2 内核 6.6.87.2，Python 3.12.3，普通用户 UID 1000 | 13 项文件树测试和 4 项 Linux 冒烟测试 | 17 项通过。真实 CLI 读取了测试进程的 PSS、活动时间线、线程等待和 cgroup v2 计数。不存在的 PID 在两条脚本入口均返回 `target_unavailable`，退出 `1`。 |
| 同一 WSL 环境，KylinBot 安装布局 | 通过 `install.sh --offline` 安装到临时目录，从安装目录之外复跑 | 安装成功，17 项通过。 |
| openKylin 3.0 VMware 虚拟机，普通用户 | 通过 VMware 只读共享目录运行新版测试 | 用户提供的终端截图显示 `Ran 17 tests in 0.895s` 和 `OK`，没有跳过项。13 项文件树测试及 4 项真实 Linux CLI 冒烟测试全部通过。 |

文件树用例覆盖 PSS 不可读、采样中 PID 复用、线程等待位置缺失、cgroup 路径不可见、资源组变化和非法参数。cgroup CPU 配额与限流计数增量由文件树用例核对。上述 Linux 冒烟采集的是测试进程所在资源组的实际计数。

## 在 Linux 或 openKylin 复跑

从仓库根目录运行以下命令。测试自行创建短时目标进程并在结束时回收。

```bash
python3 -B -m unittest discover -s skills/linux-generic/linux-process-sampling/tests -v
```

如需验证 KylinBot 的安装布局，在仓库根目录执行以下命令。自定义目标使用临时目录，保留现有 Agent 安装供日常使用。

```bash
repo="$PWD"
scratch="$(mktemp -d)"
bash "$repo/install.sh" --offline "$repo" --agent kylin-bot \
  --skill linux-process-sampling --target "$scratch/skills"
cd "$scratch"
python3 -B -m unittest discover \
  -s "$scratch/skills/linux-generic/linux-process-sampling/tests" -v
```

## openKylin 与小 K 验证范围

2026-12-05 的 openKylin 虚拟机结果来自终端直接运行测试。此次截图记录了汇总结果，未包含内核和 Python 版本或小 K 的工具调用明细。

2026-12-03 的 openKylin 3.0 虚拟机记录对应此前安装的 `linux-process`。其中点名调用的启动卡顿题展示了已安装采样器路径和 `event=ready` 输出。另一次自然语言提问的工具调用在截图中处于折叠状态，现有记录无法独立核对自动选择过程。

### 小 K 自然语言提问记录

新版导入后，用户在小 K 客户端提出文件管理器主进程与子进程的物理内存用量问题。题面未指定技能或脚本。展开的 shell 调用显示，小 K 进入已安装的 `~/.kylinbot/workspace/skills/linux-process-sampling`，执行 `python3 -B scripts/observe.py group 6440`，并读取同一 PID 的 `/proc/6440/smaps_rollup` 交叉核对。

| 核对项 | 工具输出与回答 |
|---|---|
| 统计范围 | JSON 的 `root=6440`，`members` 仅含 `peony`，`initial_count=1`，`pss_readable=1`。回答单列了两个树外的相关进程，合计只覆盖所问的进程树。 |
| PSS 合计 | JSON 的 `pss_measured_kib=89518`，成员的 `pss_kib` 与 `smaps_rollup` 的 `Pss` 均为 89,518 KiB。回答的合计和单位换算一致，约 87.4 MiB。 |
| 成员稳定性 | JSON 的 `same_tree_at_end=true`，表示这一次调用在起点与终点观察到的成员身份和父子关系一致。回答将它解读为两次调用之间不变，证据只支持单次调用的前后对照。 |

本轮在 openKylin 3.0 虚拟机上核实了自然语言触发新版 `linux-process-sampling`、实际调用采样脚本以及报告 PSS 合计的完整流程。目标在本次采样中只有一个成员。

复跑当前 `linux-process-sampling` 时，记录系统、内核、Python 和 KylinBot 版本，以及正常采样和故障场景的退出码与 JSON 摘要。检查自然语言触发时，在新会话中提出进程树 PSS 或启动卡顿问题，提供目标 PID 或复现入口，并从展开的工具调用中核对已安装脚本的路径、实参和输出。点名使用的结果可验证脚本调用，独立记录每次自然语言触发的结果。
