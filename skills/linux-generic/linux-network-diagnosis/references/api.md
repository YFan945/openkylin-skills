# 网络诊断 CLI v0.2

在技能目录执行，stdout 返回一份 JSON，`--help` 输出命令行帮助。

```text
python3 scripts/main.py [plan|diagnose] [--interface NAME] [--active --target HOST_OR_IP] [--timeout SECONDS]
```

| 参数 | 默认值 | 行为 |
| --- | --- | --- |
| action | `plan` | 计划模式只构造数据。`diagnose` 在当前 Linux 环境执行检查 |
| `--interface` | 本机各接口 | 1–15 个 ASCII 字符，首字符为字母、数字或下划线，后续可含 `_.:-`。用于限定网卡、地址、路由、按接口查询的 DNS 配置及 ICMP |
| `--target` | 无 | 单个 ASCII 主机名、IPv4 或 IPv6。主机名转小写并保留显式的根域点。IPv6 链路本地地址在主动模式下须指定接口 |
| `--active` | 关闭 | 要求显式目标。主机名先走系统 NSS 解析，再发一次 ICMP。单独传目标仍只做本地检查 |
| `--timeout` | 5 秒 | 单项检查含后备来源共用 1–10 秒预算，整次采集最多 30 秒，每次工具的 stdout 与 stderr 合计上限 256 KiB |

## 检查与证据

| ID | 实际来源 | 可用于解释的观测 |
| --- | --- | --- |
| `link` | `ip -j link show` | 接口、管理开关、内核链路状态。全机检查忽略回环，闲置网卡单独 down 不会覆盖其他可用接口 |
| `addresses` | `ip -j address show` | 接口、地址和作用域，区分仅回环或链路本地与可用于更远通信的地址 |
| `routes_ipv4`、`routes_ipv6` | `ip -j -4/-6 route show table all` | 路由条数和默认路由。两个地址族均成功读取且都未发现默认路由时，合并提示一次。策略路由和专用路由仍需按具体目的地址分析 |
| `dns_configuration` | `resolvectl dns` → `nmcli device show` 的 DNS 字段 → `/etc/resolv.conf` | 返回服务器地址及作用域，文件回退标为 system。本机 stub、转发器与实际上游可能不同 |
| `name_resolution` | `getent ahosts` | NSS 返回的地址可能来自 hosts 或缓存；解析使用系统策略，不受接口选择约束 |
| `icmp` | `ping -n -c 1`，按需加 `-I` | 对指定目标的回显结果。名称解析失败或无法观测时跳过依赖项 |

每项保留候选命令和实际尝试记录。记录含 `source`、UTC `time` 和 `exit_code`（工具未返回时为 null）。正常观测放在 `data`，读取异常放在 `error`。错误种类包括 `unavailable`、`permission_denied`、`interface_not_found`、`timeout`、`output_limit`、`command_failed`、`invalid_output` 和 `io_error`。输出超限或解析失败时丢弃不完整数据。诊断预算耗尽时，尚未运行的检查以 `reason` 说明原因。

## 状态与退出码

顶层含 `schema_version`（0.2）、`skill`、`phase`（diagnostics）、`execution_supported`（当前系统是否 Linux）、`action`、`request`、`status`、`checks`、`diagnosis` 和 `errors`。参数或平台错误时 `request`、`action` 为 null，错误详情在 `errors`。

- `planned` 表示已生成计划。检查为 `planned/skipped`，诊断为 `not_run`。
- `completed` 表示本轮检查流程结束。逐项状态为 `ok/warning/unknown/skipped`。每条 finding 给出关联的 `checks`、`status`、`message`。
- 诊断汇总优先显示 `attention`（有警告），其次 `unknown`（仍缺证据），其余为 `observed`（已完成所选观测）。同一报告可同时保留警告和未知项。被动检查无法验证外网或具体应用。
- 退出码 0 表示已返回计划或诊断报告，包括部分采集失败的报告。2 对应 `E_INVALID_ARGUMENT`，3 对应 `E_UNSUPPORTED_PLATFORM`。
