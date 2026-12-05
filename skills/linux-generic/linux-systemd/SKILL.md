---
name: linux-systemd
description: 在 openKylin/Linux 上只读巡检 systemd 服务状态与失败列表，并通过 Plan-Confirm 安全框架执行白名单受控启停、重启与重载（含 TOCTOU 状态漂移核验、受保护关键服务拦截与终态回读）。适用于查询服务是否运行、排查失败服务、安全重启用户级或白名单服务。
license: MulanPSL-2.0
metadata:
  version: "0.2.0"
---

# Linux systemd 服务管理（linux-systemd）

在目标 openKylin/Linux 环境运行 `python3 scripts/main.py <子命令>`，stdout 始终输出单个 UTF-8 JSON 文档。完整参数、JSON 契约与错误码见 [API 参考](references/api.md)，安全策略与 Plan-Confirm 协议见 [安全基线](references/security-baseline.md) 与 [Plan-Confirm 框架](references/plan-confirm-framework.md)。

## 1. 只读查询（无需确认，不改状态）

| 用户请求 | 调用命令 |
| --- | --- |
| 检查某个服务是否运行/为何失败 | `python3 scripts/main.py status --unit NAME.service --scope user`（系统级加 `--scope system`） |
| 列出运行中或已失败的服务 | `python3 scripts/main.py list --scope user --state failed` |
| 按前缀检索服务 | `python3 scripts/main.py list --scope system --pattern "kylin-*.service" --limit 50` |
| 检查本机 systemd 与确认门禁状态 | `python3 scripts/main.py verify-host --scope user` |

读取 `data.service` 与 `diagnosis.findings`。若服务为 `failed`，据实报告 `active_state`、`sub_state`、`result` 与 `exec_main_status`，并建议联动 `linux-log-analysis` 查看对应 unit 的 journal 日志，不要凭猜测臆断根因。

## 2. 受控变更四步安全闭环（仅限 `start` / `stop` / `restart` / `reload`）

默认作用域为 `user`；`system` 作用域变更默认仅允许 `config.json` 中显式列出的白名单服务，且所有受保护关键服务（`systemd-*`、`dbus*`、`polkit*`、`NetworkManager*`、`ssh*`、`lightdm*`、`ukui-*`、`kylin-wlcom*` 等）均会被策略拒绝。

1. **生成计划 Plan（不修改系统）**：
   ```bash
   python3 scripts/main.py plan restart --unit my-app.service --scope user --ttl 180
   ```
   向用户转述 `data.plan` 中的目标、作用域、当前快照（`pre_snapshot`）、风险等级（`risk_level`）、影响摘要（`impact_summary`）与过期时间（`expires_at`）。
2. **宿主显式确认（禁止自传 `--yes`）**：
   - **绝不**传递 `--yes`/`-y`/`--force`（CLI 会以 `E_MODEL_BYPASS_REJECTED` 拒绝）。
   - 若 `data.plan.host_confirmation_available` 为 `true`，由可信宿主向用户展示确认弹窗并在用户同意后签发单次 HMAC 确认回执。
   - 若为 `false`（当前宿主无确认门禁，`execution_mode == "export_only"`），**停止自动执行**，直接向用户提供 `data.plan.manual_command_text` 由用户在终端自行执行。
3. **复核并执行（防重放 + 防 TOCTOU 漂移）**：
   ```bash
   python3 scripts/main.py execute --plan-id <PLAN_ID> --receipt <RECEIPT_FILE>
   ```
   脚本会依次校验计划完整性、TTL、单次消费状态、宿主回执签名与执行前服务状态漂移；若状态相对计划期发生变化，立即中止并返回 `E_STATE_DRIFT`。
4. **回读与汇报**：
   引用 `data.post_service_state`、`data.readback_verified` 与 `evidence` 向用户汇报终态。若 `readback_verified` 为 `false`，如实报告未达预期终态并建议排查日志。

## 3. 安全红线

- 绝不索取、记录或传递用户密码；脚本始终使用 `--no-ask-password` 且不调用 `sudo`。
- 权限不足（`E_PERMISSION_DENIED`）或宿主缺少确认门禁（`E_HOST_GATE_UNAVAILABLE`）时，仅展示 `manual_command` 供用户在终端执行。
- 仅依赖 Python 3.9+ 标准库与 `systemctl`，不执行 `mask`/`unmask`/`enable`/`disable`/`daemon-reload`/`kill` 等高危或持久化变更。
