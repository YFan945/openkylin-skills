---
name: linux-network-diagnosis
description: 在 openKylin/Linux 上只读检查本机网络接口、IP、路由和 DNS 配置。适用于连不上网、网卡没有地址、域名打不开或指定目标不通，也适用于“能否解析并 ping 通 localhost”等单目标连通性检查。
license: MulanPSL-2.0
metadata:
  version: "0.2.0"
---

# Linux 网络诊断

1. 用户询问本机网络状态时，在目标 Linux 环境从技能目录运行 `python3 scripts/main.py diagnose`。用户指定网卡时加 `--interface NAME`。只想了解将做哪些检查时使用 `plan`。
2. 用户明确要求测试某个目标（包括同时检查名称解析和 ping）时，调用本技能的诊断脚本，加 `--active --target HOST_OR_IP`，使用用户给出的名称或地址。没有目标时先返回本地检查结果。IP 目标跳过名称解析。
3. 读取 stdout 的 JSON。用 `diagnosis.findings` 找出需要关注的检查，引用该项最后一次有效观测的来源和数据。遇到 `unknown` 时说明缺少什么证据。单个目标的 ICMP 结果只反映该目标的回显情况。
4. 若用户同时询问解析和 ping，分别报告 `name_resolution` 和 `icmp` 的状态与证据。若某项跳过，说明原因。遇到异常时给出对应的下一步。例如检测到网卡已启用却只有链路本地地址时，可建议核对地址分配。保持网络配置原样。向外部分享之前征得同意并移除内部地址和名称。

依赖 Python 3.9+。本机采集使用 `ip`，解析配置可回退到其他后端。无需 sudo。参数、错误码与证据格式见 [API](references/api.md)。

```bash
python3 scripts/main.py diagnose --interface eth0
python3 scripts/main.py diagnose --active --target localhost --timeout 3
```
