# Linux systemd 服务管理 Skill（`linux-systemd`）

中文 | [English](README.en.md)

面向 openKylin 2.0 / 3.0 及通用 Linux 的系统级 systemd 服务管理技能，同时承载小组通用 **Plan-Confirm 安全框架** 的参考实现与安全基线。

## 核心特性

- **机器可读只读巡检**：通过 `systemctl show` 采集确定性属性（`LoadState`、`ActiveState`、`SubState`、`MainPID`、`InvocationID`、`NeedDaemonReload`、`NRestarts` 等）；`list` 在 openKylin 2.0/3.0（systemd 255/259）优先使用 `--output=json`，旧版 systemd 自动回退 `--plain --no-legend`。
- **Plan-Confirm 四步安全闭环**：
  1. **Plan**：绑定目标、作用域、操作前状态快照（`pre_snapshot`）、防篡改 SHA-256 摘要与 TTL；
  2. **Confirm**：由可信宿主签发单次 HMAC-SHA256 确认回执（或真实交互式终端输入精确确认短语），**显式拒绝模型自传 `--yes`/`--force`**；宿主未接入确认门禁时自动降级为 `export_only`（只读 + 计划导出）；
  3. **Verify & Execute**：校验防重放、防篡改、TTL、策略基线与 **TOCTOU 状态漂移**，使用 `shell=False` + `--no-ask-password` 执行白名单动作，绝不静默提权；
  4. **Readback & Audit**：强制回读终态核验预期条件（含 `restart` 核验 `InvocationID` 变化），写入 IP/MAC/凭据脱敏的 `0600` 审计日志。
- **openKylin 深度适配**：安全基线内置 `ukui-*`、`kylin-wlcom*`、`kylin-session*`、`lightdm*`、`pipewire*`、`pulseaudio*`、`gvfs-*`、`xdg-desktop-portal*`、`fcitx*`、`ibus*`、`NetworkManager*`、`systemd-*`、`dbus*`、`polkit*`、`ssh*` 等关键服务保护清单；非交互 `user` 作用域下自动探测当前 UID 的 `/run/user/<uid>/bus` 并在总线不可达时给出清晰诊断；服务失败时推荐联动仓库已有 `linux-log-analysis` 技能定位日志。
- **零外部依赖**：纯 Python 3.9+ 标准库实现，自包含目录，兼容 `install.sh` 一键安装至 OpenClaw、KylinBot、WorkBuddy 等宿主。

## 快速开始

在技能目录（或任意目录指定绝对路径）运行，stdout 返回单个 UTF-8 JSON 文档：

```bash
# 1. 探测本机 systemd 版本、总线连通性与宿主确认门禁状态
python3 scripts/main.py verify-host --scope user

# 2. 只读列出失败的 user 级服务
python3 scripts/main.py list --scope user --state failed

# 3. 只读查看单个服务状态与诊断线索
python3 scripts/main.py status --unit my-worker.service --scope user

# 4. 生成受控重启计划（不修改系统状态）
python3 scripts/main.py plan restart --unit my-worker.service --scope user --ttl 180

# 5a. 交互式终端手动确认执行（需输入精确确认短语 `CONFIRM restart my-worker.service`）
python3 scripts/main.py execute --plan-id <PLAN_ID> --interactive

# 5b. 可信宿主/人类审批签发器闭环执行（由独立终端/桌面弹窗签发单次 HMAC 回执）
python3 scripts/host_approver.py init-secret --secret-file ~/.config/openkylin-host/confirm.key
export OPENKYLIN_CONFIRM_SECRET_FILE=~/.config/openkylin-host/confirm.key
python3 scripts/host_approver.py approve --plan-id <PLAN_ID> --ui auto
python3 scripts/main.py execute --plan-id <PLAN_ID> --receipt ~/.local/state/openkylin-skills/linux-systemd/receipts/<PLAN_ID>.receipt.json
```

## 目录结构

```text
linux-systemd/
├── SKILL.md                           # 技能说明（Agent 渐进式加载入口）
├── README.md                          # 本文档
├── README.en.md                       # 英文文档
├── config.json                        # 安全基线策略配置（受保护服务清单/白名单/TTL/超时）
├── scripts/
│   ├── __init__.py
│   ├── plan_confirm.py                # 通用 Plan-Confirm 安全框架（可供其他写技能复用）
│   ├── systemd_ops.py                 # systemctl 机器可读采集、安全子进程、回读与环境探测
│   ├── main.py                        # CLI 入口与统一 JSON 契约编排
│   └── host_approver.py               # 宿主/人类侧参考确认签发器（TTY 短语 / zenity 弹窗签发 HMAC 回执）
├── references/
│   ├── api.md                         # CLI 接口、JSON 字段与错误码规范
│   ├── plan-confirm-framework.md      # Plan-Confirm 通用安全框架设计规范
│   ├── security-baseline.md           # linux-systemd 安全基线与威胁模型
│   └── testing.md                     # 测试矩阵与 openKylin 真机验证方案
└── tests/
    ├── test_contract.py               # CLI 契约、入参防线与模型绕过拒绝测试
    ├── test_plan_confirm.py           # Plan-Confirm 安全机制专项测试
    ├── test_systemd_ops.py            # systemd 查询、四步闭环、漂移与异常测试
    ├── test_host_approver.py          # 宿主参考确认签发器（TTY / zenity / 防绕过）测试
    └── test_linux_readonly.py         # Linux 真实 systemd 只读冒烟测试（非 Linux 自动跳过）
```

## 安装与 KylinBot 0.7.5 接入说明

在仓库根目录执行安装脚本（支持离线本地安装）：

```bash
# 安装到 KylinBot 0.7.5（install.sh 已默认对 kylin-bot 使用 flat 扁平布局）
bash install.sh --offline . --agent kylin-bot --skill linux-systemd

# 验证安装发现结果
kylin-bot skills list
```

- 若 KylinBot 配置启用了技能白名单，请在配置 `[skills].enabled_skills` 中加入 `linux-systemd`。
- 如此前按旧版嵌套布局安装到了 `~/.kylinbot/workspace/skills/linux-generic/linux-systemd/`，建议清理旧目录后用新版 `install.sh` 重装（或显式指定 `--layout flat`）。

## 自动测试与实机验证

```bash
# 运行全部自动测试（在技能目录）
python3 -m unittest discover -s tests -v

# 运行仓库 UTF-8 无 BOM 编码检查（在仓库根目录）
python3 scripts/check-encoding.py
```

已在 openKylin 3.0（`huanghe`、x86_64、systemd `259`、Python `3.12.2`）虚拟机完成完整 CLI 安全闭环实测及 KylinBot 0.7.5 自然语言端到端验证（openKylin 2.0 及 ARM64/LoongArch/RISC-V 待补充实测），详见 [测试与验证文档](references/testing.md)。

## 文档索引

- Agent 触发与工作流：[SKILL.md](SKILL.md)
- CLI 参数与 JSON 契约：[接口文档](references/api.md)
- 牵头设计的通用确认框架：[Plan-Confirm 安全框架规范](references/plan-confirm-framework.md)
- 威胁模型与策略清单：[安全基线](references/security-baseline.md)
- 用例清单与真机核验：[测试与验证文档](references/testing.md)
