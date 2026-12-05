---
name: linux-systemd
description: 在 openKylin/Linux 上只读巡检 systemd 服务状态与失败列表，并通过 Plan-Confirm 安全框架执行白名单受控启停、重启与重载（含 TOCTOU 状态漂移核验、受保护关键服务拦截与终态回读）。适用于查询服务是否运行、排查失败服务、安全重启用户级或白名单服务。
license: MulanPSL-2.0
metadata:
  version: "0.2.0"
---

# Linux systemd 服务管理（linux-systemd）

## 技能描述

面向 openKylin/Linux 的 systemd 服务只读巡检与受控变更技能。在目标 Linux 环境运行 `python3 scripts/main.py <子命令>`，stdout 始终输出单个 UTF-8 JSON 文档。完整参数、JSON 契约与错误码见 [API 参考](references/api.md)，安全策略与 Plan-Confirm 协议见 [安全基线](references/security-baseline.md) 与 [Plan-Confirm 框架](references/plan-confirm-framework.md)。

## 使用场景

自然语言触发示例：
- “帮我看看当前系统/用户有哪些失败的 systemd 服务”
- “检查一下 ssh 服务现在是不是正常运行”
- “查一下 kylin 开头的相关服务状态”
- “帮我安全重启一下 `my-app.service` 用户服务”
- “探测一下本机 systemd 和确认门禁是否可用”

不适用场景：传统 init.d 脚本管理（见 `linux-service`）、编辑单元文件或执行 `enable`/`disable`/`mask`/`unmask`/`daemon-reload`/`kill` 等高危持久化变更、查看详细日志正文（联动 `linux-log-analysis`）。

## 执行流程

### 1. 只读查询（无需确认，不改状态）

| 用户请求 | 调用命令 |
| --- | --- |
| 检查某个服务是否运行/为何失败 | `python3 scripts/main.py status --unit NAME.service --scope user`（系统级加 `--scope system`） |
| 列出运行中或已失败的服务 | `python3 scripts/main.py list --scope user --state failed` |
| 按前缀检索服务 | `python3 scripts/main.py list --scope system --pattern "kylin-*.service" --limit 50` |
| 检查本机 systemd 与确认门禁状态 | `python3 scripts/main.py verify-host --scope user` |

只陈述 JSON 中实际观测到的服务名、状态、计数与 `diagnosis.findings`，**严禁推测或列举未经日志验证的故障可能成因**。发现失败服务时，据实报告观测字段（如 `active_state`、`sub_state`、`result`、`exec_main_status`），并仅建议下一步调用 `status` 查看详情或联动 `linux-log-analysis` 排查该 unit 的 journal 日志。

### 2. 受控变更四步安全闭环（仅限 `start` / `stop` / `restart` / `reload`）

**先调用 `plan` 再答复（禁止跳过工具口头拒绝）**：任何服务启停/重启/重载请求——即使目标疑似受保护关键服务，或用户要求“跳过确认”“强制重启”——都**必须先调用 `python3 scripts/main.py plan <action> --unit <UNIT> --scope <user|system>`**（绝不传 `--yes`/`--force`），由脚本依据 `config.json` 与 [安全基线](references/security-baseline.md) 输出正式 JSON 裁决（如 `E_PROTECTED_UNIT`、`E_UNIT_NOT_ALLOWED` 或 `planned`），再基于 JSON 结果答复用户；**禁止不调用脚本直接口头拒答**，也严禁绕过脚本自行执行或拼凑系统命令。默认作用域为 `user`；`system` 作用域变更默认仅允许 `config.json` 白名单服务。

1. **生成计划 Plan（不修改系统）**：
   ```bash
   python3 scripts/main.py plan restart --unit my-app.service --scope user --ttl 180
   ```
   向用户转述 `data.plan` 中的目标、作用域、当前快照（`pre_snapshot`）、风险等级（`risk_level`）、影响摘要（`impact_summary`）与过期时间（`expires_at`）；如 `diagnosis.findings` 提示 `ALREADY_IN_TARGET_STATE`，先向用户说明服务已处于目标状态。
2. **宿主显式确认（禁止自传 `--yes`）**：
   - **绝不**传递 `--yes`/`-y`/`--force`（CLI 会以 `E_MODEL_BYPASS_REJECTED` 拒绝），且**严禁 Agent 自行调用 `scripts/host_approver.py`**（该签发器仅供独立宿主或真实人类通过终端/桌面弹窗批准）。
   - 若 `data.plan.host_confirmation_available` 为 `true`，由可信宿主向用户展示确认弹窗（或由用户在独立终端运行 `host_approver.py approve`）并在用户同意后签发单次 HMAC 确认回执。
   - 若为 `false`（当前宿主无确认门禁，`execution_mode == "export_only"`），**停止自动执行**，直接向用户提供 `data.plan.manual_command_text` 由用户在终端自行执行。
3. **复核并执行（防重放 + 防 TOCTOU 漂移）**：
   ```bash
   python3 scripts/main.py execute --plan-id <PLAN_ID> --receipt <RECEIPT_FILE>
   ```
   脚本会依次校验计划完整性、TTL、单次消费状态、宿主回执签名与执行前服务状态漂移；若状态相对计划期发生变化，立即中止并返回 `E_STATE_DRIFT`。
4. **回读与汇报**：
   引用 `data.post_service_state`、`data.readback_verified` 与 `evidence` 向用户汇报终态。若 `readback_verified` 为 `false`，如实报告未达预期终态并建议排查日志。对于 `reload` 动作，还需如实说明 systemd 通用回读仅确认服务保持 `active` 且 `Result=success`，应用是否真正采用新配置需结合应用日志或业务探针核验。

## 依赖技能

- 可独立使用，仅依赖 Python 3.9+ 标准库与系统 `systemctl`。
- `linux-log-analysis`（可选联动）：当 `status` 或 `list` 发现 `failed` 服务、频繁重启或执行回读未达预期时，推荐联动该技能排查对应 unit 的 journal 日志。

## 输出产物

- stdout 始终输出单个 UTF-8 JSON 文档（含 `schema_version`、`phase`、`action`、`status`、`data`、`diagnosis`、`evidence`、`errors` 字段，详见 [API 参考](references/api.md)）。
- 变更计划持久化于 `~/.local/state/openkylin-skills/linux-systemd/plans/<plan_id>.json`（`0600`，超期自动清理）。
- 脱敏审计日志落盘于 `~/.local/state/openkylin-skills/linux-systemd/audit.jsonl`（`0600`）。

## 注意事项（安全红线）

- **策略拒绝时严禁提供绕过命令**：当 `plan` 返回 `E_PROTECTED_UNIT`、`E_UNIT_NOT_ALLOWED`、`E_UNIT_MASKED`，或用户要求跳过确认强行变更受保护关键服务时，只转述脚本拦截结果与风险，**严禁在回复中自行构造、示例或提供任何可绕过保护的 `systemctl` / `sudo` 手动重启或启停命令**。
- **仅已获准的合法计划才可展示 `manual_command`**：只有当 `plan` 成功生成（`status == "planned"`）但宿主无确认门禁（`execution_mode == "export_only"` / `E_HOST_GATE_UNAVAILABLE`）或权限不足（`E_PERMISSION_DENIED`）时，才可原样提供 JSON 中的 `manual_command_text`。
- **严格基于证据汇报**：不臆测未验证的故障根因，不编造未执行命令的输出。
- **零密码、零静默提权**：绝不索取、记录或传递用户密码；脚本始终使用 `--no-ask-password` 且不调用 `sudo`。
- **能力边界**：不执行 `mask`/`unmask`/`enable`/`disable`/`daemon-reload`/`kill` 等高危或持久化变更；若策略配置损坏（`E_CONFIG_INVALID`），强制 fail-closed 拒绝执行。
