# `linux-systemd` CLI 与 JSON 接口参考（v0.2）

从技能目录（或使用脚本绝对路径）运行 `python3 scripts/main.py <子命令> [参数]`，stdout 始终输出单个 UTF-8 JSON 文档。

---

## 1. 子命令总览

```text
python3 scripts/main.py status --unit NAME[.service] [--scope user|system] [--timeout 1..30]
python3 scripts/main.py list [--scope user|system] [--state all|running|failed|inactive|activating|deactivating|reloading|dead|exited] [--pattern GLOB] [--limit 1..200] [--timeout 1..30]
python3 scripts/main.py verify-host [--scope user|system] [--timeout 1..30]
python3 scripts/main.py plan <start|stop|restart|reload> --unit NAME[.service] [--scope user|system] [--ttl 30..600] [--reason TEXT] [--timeout 1..30]
python3 scripts/main.py execute --plan-id HEX32 [--receipt FILE | --receipt-json JSON | --interactive] [--timeout 1..30]
python3 scripts/main.py inspect-plan --plan-id HEX32
```

### 参数校验规则

- `--unit`：ASCII 字符串，禁止以 `-` 或 `.` 开头，禁止包含 `..`、`/`、`\`、通配符或 shell 元字符；禁止非 `.service` 单元后缀（如 `.socket`/`.target`/`.mount`/`.timer`/`.slice`）；省略后缀时自动规范化为 `<name>.service`。写操作拒绝未带实例名的模板服务（如 `worker@.service`）。
- `--scope`：`user`（默认）或 `system`。
- `--pattern`（仅 `list`）：安全 ASCII 通配符，禁止以 `-` 开头或包含路径字符。
- `--ttl`（仅 `plan`）：30–600 整数秒，默认 180 秒。
- `--timeout`：1–30 整数秒（只读默认 10 秒，执行默认 15 秒）。
- `--plan-id`：严格 32 位小写十六进制字符串，杜绝路径穿越。
- **禁止参数**：`-y`、`--yes`、`--force`、`--auto-approve` 会被显式拦截并返回 `E_MODEL_BYPASS_REJECTED`（退出码 2）。

---

## 2. 统一 JSON 契约

所有成功与错误返回均遵循同一顶层结构：

```json
{
  "schema_version": "0.2",
  "skill": "linux-systemd",
  "phase": "read | plan | execute | inspect",
  "execution_supported": true,
  "action": "status | list | verify-host | plan | execute | inspect-plan | null",
  "status": "ok | planned | completed | partial | error",
  "request": { "...": "..." },
  "data": { "...": "..." },
  "diagnosis": {
    "status": "observed | attention | unknown | not_run",
    "findings": [
      {
        "severity": "warning | info",
        "code": "SERVICE_FAILED",
        "message": "...",
        "suggested_skill": "linux-log-analysis"
      }
    ]
  },
  "evidence": [
    {
      "check": "systemctl_show",
      "command": ["systemctl", "--user", "show", "--no-pager", "..."],
      "exit_code": 0,
      "duration_ms": 18,
      "outcome": "ok",
      "time": "2026-12-05T10:00:00Z"
    }
  ],
  "errors": []
}
```

### 各子命令关键 `data` 字段

1. **`status`**：`scope`、`service`（含 `unit`、`description`、`load_state`、`active_state`、`sub_state`、`unit_file_state`、`main_pid`、`invocation_id`、`n_restarts`、`need_daemon_reload`、`fragment_path`、`result`、`exec_main_status`、`memory_current_bytes`、`can_reload`）、`protected_by_baseline`、`protected_rule`。
2. **`list`**：`scope`、`state_filter`、`pattern`、`format_used`（`json` 或 `plain`）、`total_matched`、`returned_count`、`truncated`、`failed_count`、`failed_units`、`failed_units_truncated`、`services`。
3. **`verify-host`**：`platform`、`os_release`、`systemctl_available`、`systemd_version`、`systemd_major`、`json_list_supported`、`scope`、`scope_manager_state`、`current_uid`、`is_root`、`host_confirmation_gate`、`recommended_mode`。
4. **`plan`**：`plan`（含 `plan_id`、`plan_digest`、`snapshot_digest`、`pre_snapshot`、`risk_level`、`impact_summary`、`expires_at`、`manual_command`、`manual_command_text`、`host_confirmation_available`、`execution_mode`）、`current_service_state`、`next_step`（若服务已处于目标状态，`diagnosis.findings` 包含 `ALREADY_IN_TARGET_STATE`）。
5. **`execute`**：`plan_id`、`mutation`、`scope`、`unit`、`confirmation`、`drift_checked`、`pre_snapshot`、`post_service_state`、`readback_verified`、`readback_summary`、`readback_check`（`reload` 时额外包含 `app_config_reload_verified: false` 以明示需应用侧核验配置生效）、`audit_recorded`、`audit_recorded_at`。
6. **宿主侧参考确认签发器（仅限独立宿主或真实人类调用，严禁 LLM 调用）**：
   - `python3 scripts/host_approver.py init-secret --secret-file <PATH> [--rotate]`
   - `python3 scripts/host_approver.py approve --plan-id HEX32 [--secret-file <PATH>] [--out <RECEIPT>] [--ui auto|tty|zenity] [--approver NAME]`

---

## 3. 退出码与错误码对照表

| 退出码 | 典型错误码 | 含义与建议处置 |
| --- | --- | --- |
| `0` | 无 | 查询成功、计划已生成、`verify-host` 探测完成（含非 Linux 的 `partial`），或受控变更完成且回读达标 |
| `1` | `E_UNIT_NOT_FOUND`、`E_INVALID_STATE`、`E_USER_BUS_UNAVAILABLE`、`E_SYSTEMD_UNAVAILABLE`、`E_TIMEOUT`、`E_OUTPUT_LIMIT`、`E_COMMAND_FAILED`、`E_INVALID_OUTPUT` | 系统/服务状态异常（如对非 `active` 服务 `reload`）或回读未达预期终态（`status="partial"`），按 `diagnosis` / `errors` 排查 |
| `2` | `E_INVALID_ARGUMENT`、`E_MODEL_BYPASS_REJECTED`、`E_ACTION_NOT_SUPPORTED` | 参数非法、拦截到 `--yes`/`--force` 绕过或服务不支持 `reload`（`CanReload=no`） |
| `3` | `E_UNSUPPORTED_PLATFORM`、`E_TOOL_UNAVAILABLE` | 非 Linux 平台或缺少 `systemctl` |
| `4` | `E_HOST_GATE_UNAVAILABLE`、`E_HOST_GATE_MISCONFIGURED`、`E_CONFIRMATION_REQUIRED`、`E_CONFIRMATION_TIMEOUT`、`E_CONFIRMATION_INVALID`、`E_CONFIRMATION_REPLAY`、`E_PLAN_NOT_FOUND`、`E_PLAN_EXPIRED`、`E_PLAN_ALREADY_USED`、`E_PLAN_TAMPERED`、`E_STATE_CORRUPTED` | 确认门禁未就绪（降级 export_only）、确认超时、计划/回执未通过校验或防重放记录损坏（fail-closed） |
| `5` | `E_PROTECTED_UNIT`、`E_UNIT_NOT_ALLOWED`、`E_SCOPE_DENIED`、`E_UNIT_MASKED`、`E_CONFIG_INVALID`、`E_STATE_DRIFT`、`E_PERMISSION_DENIED` | 安全策略拦截（含 Alias 规范名二次校验）、策略配置损坏（fail-closed）、TOCTOU 状态漂移中止或权限不足（绝不静默提权） |
