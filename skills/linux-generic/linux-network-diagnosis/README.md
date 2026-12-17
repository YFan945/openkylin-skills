# Linux 网络诊断 Skill

中文 | [English](README.en.md)

当用户说“连上 WiFi 但打不开网页”时，这个 Skill 可以在 Linux 上检查网卡是否启用、是否取得地址、路由表里有无默认路由，以及系统配置了哪些解析器。用户指定目标时，还能检查该名称是否有解析结果、该目标是否响应一次 ping。

## 快速运行

在技能目录执行，使用 Python 3.9+ 标准库，无需 sudo。

```bash
# 查看准备执行的检查
python3 scripts/main.py plan

# 读取本地网络状态
python3 scripts/main.py diagnose

# 限定网卡，替换为本机实际接口名
python3 scripts/main.py diagnose --interface eth0

# 检查本机名称解析和回环连通性
python3 scripts/main.py diagnose --active --target localhost
```

脚本把结果写到 stdout。先看 `diagnosis.findings`，再按检查 ID 查看 `checks[].evidence`。例如同时缺少 IPv4 和 IPv6 默认路由时，报告会提示检查外出路由，局域网内的特定目标仍可能可达。若读取命令超时，该项会保留 `timeout` 证据，其他可完成的检查仍会返回结果。

主要依赖是 iproute2 的 `ip`。解析配置依次尝试 `resolvectl`、`nmcli` 和系统解析配置文件。主动模式使用 `getent` 和 `ping`。报告含本地地址和用户指定的目标，请在本机查看。

## 开发与验证

运行自动测试用 `python3 -m unittest discover -s tests -v`。共 29 项，缺少 getent 或 ping 时跳过主动回环用例。openKylin 虚拟机与 Ubuntu WSL2 已验证本地诊断、localhost 探测和隔离网络故障报告。

在已测试的 KylinBot 0.7.5 环境中，工作区通过 `~/.kylinbot/workspace/skills/linux-network-diagnosis/SKILL.md` 访问技能，`kylin-bot skills list` 可检查安装结果。使用启用名单的配置还需在 `[skills].enabled_skills` 中加入 `linux-network-diagnosis`。测试者已在 openKylin 虚拟机上确认 KylinBot 能自动触发本技能，详见下方测试记录。

- Agent 触发与调用示例见 [SKILL.md](SKILL.md)
- 参数、输出和故障解释见 [接口文档](references/api.md)
- 正常与异常场景、复现命令见 [测试记录](references/testing.md)
