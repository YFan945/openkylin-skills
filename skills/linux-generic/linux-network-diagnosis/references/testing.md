# 网络诊断验证记录

在技能目录运行 `python3 -m unittest discover -s tests -v`。契约测试检查默认计划、接口与目标、主动开关、无效入参、平台限制及 CLI JSON。诊断测试使用合成命令输出覆盖下列场景，每个断言对应用户实际会看到的结果。

| 场景 | 断言 |
| --- | --- |
| IPv4 目标可达 | 跳过主机名解析，记录目标的 ICMP 回应 |
| 只有 IPv6 默认路由 | 不触发双栈缺默认路由告警 |
| 网卡断开 | 链路检查标为 warning |
| 只有链路本地地址 | 提示核对地址分配 |
| 只有局域网专用路由 | 两个地址族合并生成一条默认路由提示 |
| IP 能 ping 通，主机名解析失败 | 两次请求分别记录观测，名称失败时跳过该目标的 ping |
| 解析成功但无 ICMP 回应 | 告警只关联 ICMP |
| 默认被动诊断 | 实际调用列表只含本地检查 |
| DNS 配置工具缺失 | 记录失败来源，先回退到 nmcli，再到全局文件，保留作用域 |
| 权限不足、超时、数据不可解析 | 区分失败原因，其他独立检查仍有证据 |

Linux 上另有两个真实子进程测试，分别验证超时终止和超量输出中止。Windows 跳过这两项和六项 Linux CLI 测试。缺少 getent 或 ping 时，Linux 跳过主动回环成功用例。另用模拟的 ping 缺失场景验证名称解析仍成功，ICMP 标为 unknown，证据记录 unavailable。

## 2026-11-23 执行记录

- Ubuntu 24.04.4 LTS、WSL2、Python 3.12.3，22 项测试通过。Windows、Python 3.12.7，20 项通过，2 项 Linux 专用测试跳过。
- 执行 `python3 scripts/main.py diagnose`。接口、地址、IPv4 路由、IPv6 路由、DNS 配置共五项返回 ok，证据来源为 ip 和 resolvectl，两项主动检查返回 skipped。
- 执行 `python3 scripts/main.py diagnose --active --target localhost`。名称解析与 ICMP 均返回 ok。该次验证目标为回环。
- 执行 `unshare --user --map-root-user --net python3 scripts/main.py diagnose`。在临时网络命名空间中，结果为 attention，包含无可用外部接口、无链路以外可用地址和双栈均无默认路由三条发现。该命令依赖内核允许创建用户和网络命名空间。
- 用仓库的 `install.sh --offline` 在两个临时目录分别验证自定义嵌套布局和 WorkBuddy 平铺布局。两份安装副本均从技能目录以外运行，localhost 探测返回 ok，传入不存在的接口时链路证据返回 `interface_not_found`。自定义布局的安装副本另通过全部 22 项自动测试。

## 2026-11-27 openKylin 虚拟机

用户在虚拟机中运行自动测试，终端截图显示 22 项通过，用时 0.452 秒。随后执行默认的 `diagnose`，从保存的 JSON 报告读出 `{"status":"observed","findings":[]}`。本次被动诊断未报告异常或缺失观测。

用户执行 `diagnose --active --target localhost`，从回环报告读出的 `name_resolution` 和 `icmp` 均为 `ok`。

用户执行 `unshare --user --map-root-user --net python3 scripts/main.py diagnose`。隔离网络下，报告从默认诊断的 `observed` 变为 `attention`，三项 `warning` 分别对应链路、链路以外可用的地址和双栈默认路由缺失。

## 2026-12 KylinBot 0.7.5

根据用户提供的虚拟机排查结果，工作区技能根目录下有指向分类目录中技能的软链接，`skills list` 列出了 `linux-network-diagnosis v0.2.0`。用户随后将技能加入 `[skills].enabled_skills` 并验证了配置。

点名使用技能时，KylinBot 回复中给出了诊断脚本命令，并报告 localhost 名称解析与 ICMP 均为 `ok`。只用自然语言提问时也收到了回环成功的回复。当时留存的回复未附关联的工具事件，仅凭该轮回复无法确认是否自动选用了诊断脚本。

## 2026-12-07 CLI 回归与 KylinBot 回环诊断

新增六项 Linux CLI 子进程测试，覆盖被动诊断、localhost 名称解析与 ICMP 回显、非法接口名，以及超时参数为 0、11 和非整数的情况。主动用例依赖本地安装的 `getent`、`ping` 及回环 ICMP 权限。虚拟机报告 28 项通过，12 月 8 日在 Ubuntu WSL2 复测。

[任务内调用记录与脱敏报告](evidence/agent-call-evidence.md) 记录了整理测试证据时执行的脚本及其结果。12 月 8 日虚拟机核查确认，原摘要中的示例问句缺少对应的用户消息。

## 2026-12-08 KylinBot 新会话自然语言测试

北京时间 21:19，用户在新会话中请求检查 localhost 的解析和回环连通性。导出的两个 shell 事件分别执行了 `getent hosts localhost` 和 `ping -c 4 localhost`。按调用 ID 匹配的返回显示，名称解析得到 `::1`，IPv4 回环 ping 四发四收，两条命令均退出 0。本轮完成了用户请求，未调用技能诊断脚本。记录未提供该会话的可用技能清单，无法据此判断选择原因。

导出片段包含[用户提问](evidence/2026-12-08-localhost/user_prompt.txt)、[工具调用](evidence/2026-12-08-localhost/tool_calls.txt)和[配对返回](evidence/2026-12-08-localhost/tool_results.txt)。公开副本将会话与调用标识一致替换为代号，并略去用户主目录名。

## 2026-12-17 自动触发复测反馈

测试者确认，KylinBot 在 openKylin 虚拟机中能够根据自然语言请求自动触发 `linux-network-diagnosis`。本次结论来自测试者反馈，未附该轮工具调用日志。上方 12 月 8 日的日志仅对应当时的测试。
