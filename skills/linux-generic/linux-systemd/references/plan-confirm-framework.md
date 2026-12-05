# Plan-Confirm 通用安全框架规范（v1.0）

本文档定义 openKylin 系统级 Agent Skills 写操作的统一 **Plan-Confirm 安全框架**，由 `linux-systemd` 模块牵头设计并落地于 `scripts/plan_confirm.py`（纯 Python 3.9+ 标准库），可供小组其他写操作技能（如 `linux-process`、`linux-cron`、`linux-firewall`、`linux-mount`）直接复用。

---

## 1. 设计目标与信任边界

在系统级 Agent 场景中，大语言模型（LLM）本身属于**不可信决策输入面**（可能受到提示词注入、上下文幻觉或误解用户意图的影响）。因此：

1. **文档 ≠ 权限**：`SKILL.md` 中的操作流程仅用于引导模型，绝不充当操作系统安全边界。
2. **禁止模型自传 `--yes`**：模型传入 `--yes`/`-y`/`--force` 等布尔参数无法证明真实人类已审阅并批准计划，任何写操作 Skill 必须显式拒绝此类绕过参数（`E_MODEL_BYPASS_REJECTED`）。
3. **四步安全闭环不可跳步**：所有系统状态变更必须严格经过 **Plan（计划）→ Confirm（宿主显式确认）→ Verify & Execute（复核防漂移执行）→ Readback & Audit（终态回读与脱敏留痕）**。
4. **缺门禁诚实降级**：当 Agent 宿主尚未接入可信确认通道时，绝不为了“跑通演示”放宽安全门槛，而是自动降级为 **`export_only`（只读 + 计划导出）**，输出安全、明确的 `manual_command` 交由用户在终端自行执行。

---

## 2. 四步闭环与状态机

```text
[用户请求变更]
      │
      ▼
  (1) PLAN（只读）
      ├─ 入参白名单校验 + 策略基线评估（黑名单/白名单/作用域）
      ├─ 采集目标操作前快照 pre_snapshot
      ├─ 计算 snapshot_digest & plan_digest (SHA-256)
      ├─ 绑定 TTL (30~600s, 默认 180s) 并持久化为 status="pending" (0600)
      └─ 探测宿主确认门禁 → execution_mode = "host_confirmed_execute" | "export_only"
      │
      ├── 若无宿主确认门禁（非交互环境）──► 返回 manual_command，用户终端手动执行
      │
      ▼
  (2) CONFIRM（可信宿主或真实 TTY）
      ├─ 渠道 A（Agent 宿主）：宿主向用户展示计划，批准后使用宿主密钥签发单次 HMAC-SHA256 回执
      └─ 渠道 B（人工终端）：真实 TTY 要求键入精确短语 `CONFIRM <action> <target>`
      │
      ▼
  (3) VERIFY & EXECUTE
      ├─ 加载计划 → 校验 snapshot_digest / plan_digest（防篡改）
      ├─ 校验 status=="pending"（防重放）与 now <= expires_at（防过期）
      ├─ 复核策略基线（防止计划期后策略收紧）
      ├─ 校验回执签名、plan_id/plan_digest 绑定、签发时间窗与单次 nonce（防伪造与跨计划重放）
      ├─ 执行前重采快照对比关键字段 → 有差异则标记 aborted_drift 并中止（防 TOCTOU 漂移）
      ├─ 先原子标记 status="consumed" 并写入 `execution_started` 审计事件，再以 shell=False + 无提权方式执行白名单命令
      └─ 失败则在锁内标记 status="failed" 并记录 `execution_failed` 审计日志
      │
      ▼
  (4) READBACK & AUDIT
      ├─ 强制回读终态并核验预期条件（不凭 exit_code==0 报喜）
      └─ 追加脱敏审计记录至 audit.jsonl (0600)
```

计划持久化状态集合：
- `pending`：已生成待确认，在 TTL 内可被消耗一次。
- `consumed`：已通过复核并进入执行（终态，不可复用）。
- `failed`：执行阶段系统命令失败（终态，不可复用）。
- `expired`：超过 `expires_at` 被拒绝（终态，不可复用）。
- `aborted_drift`：执行前检测到 TOCTOU 状态漂移而中止（终态，不可复用）。
- `aborted_policy`：执行前复核命中收紧后的安全策略而中止（终态，不可复用）。

---

## 3. 宿主签名确认回执契约（Channel A）

当可信宿主（如 KylinBot、OpenClaw、WorkBuddy 或外部审批网桥）支持原生确认弹窗时，按以下契约与 Skill 集成：

1. **宿主密钥准备与同 UID 信任前提**：
   - 宿主生成长度 ≥ 16 字节（推荐 32 字节）的随机密钥，写入仅属主可读文件（POSIX 权限必须为 `0600`，不允许组或其他用户可读，否则框架以 `E_HOST_GATE_MISCONFIGURED` 拒绝加载）。
   - 启动 Skill 子进程时通过环境变量 `OPENKYLIN_CONFIRM_SECRET_FILE` 注入路径。密钥内容**绝不**进入 LLM Prompt 或上下文窗口。
   - **信任边界说明**：若 Agent 宿主的 shell/文件读取工具与 Skill 进程运行在同一系统 UID 下且未隔离密钥路径，受提示词注入的 Agent 理论上可读取同属主的 `0600` 文件并伪造签名。因此生产接入该通道时，密钥应由独立特权/沙箱隔离宿主进程持有，或由宿主工具沙箱明确禁止 Agent 读取该密钥路径；尚未具备该隔离能力的宿主应保持默认 `export_only` 模式。
2. **回执 JSON 格式**：
   ```json
   {
     "version": "1",
     "plan_id": "<32位小写十六进制>",
     "plan_digest": "<64位SHA-256十六进制>",
     "nonce": "<16-128位随机nonce>",
     "approved_at": "2026-12-05T10:01:00Z",
     "approver": "kylinbot-ui",
     "signature": "<HMAC-SHA256十六进制>"
   }
   ```
3. **签名计算规范**：
   - 对 `{approved_at, approver, nonce, plan_digest, plan_id, version}` 按 `sort_keys=True, separators=(",", ":")` 序列化为 UTF-8 规范 JSON；
   - 计算 `HMAC-SHA256(host_secret, canonical_json_bytes).hexdigest()`；
   - 校验端使用 `hmac.compare_digest` 恒定时间比对，并检查：
     - `plan_id` 与 `plan_digest` 精确匹配当前计划；
     - `created_at - 30s <= approved_at <= min(now + 30s, expires_at)`；
     - `nonce` 未出现在已消费列表 `used_nonces.json` 中。
4. **独立宿主侧参考签发器（`scripts/host_approver.py`）**：
   - 针对尚未原生实现审批弹窗的宿主（如 KylinBot 0.7.5），本技能提供独立参考签发器 `scripts/host_approver.py`，供人类操作者在独立终端（TTY 精确短语）或 openKylin 桌面环境（`zenity` 图形确认框）中审阅计划并签发单次 HMAC 回执，随后可将回执路径交回 Agent 或 CLI 执行 `execute --receipt`。
   - 该签发器显式拦截 `--yes`/`--force` 并拒绝无 TTY 且无图形会话的静默运行，确保 LLM 无法自签回执。

---

## 4. 跨技能复用指南

其他写操作 Skill（例如 `linux-process` 受控发送 `SIGTERM`）只需直接复用 `plan_confirm.py` 的核心组件：

1. **定义目标快照字段**：例如进程管理使用 `(pid, start_time_ticks, uid, comm, cmdline_digest)` 替代 systemd 的 `DRIFT_SNAPSHOT_FIELDS`。
2. **复用 `PolicyEngine` / 自定义策略**：拦截受保护目标（如 PID 1、自身进程、桌面会话关键进程）。
3. **复用 `PlanStore`、`verify_host_receipt`、`verify_interactive_tty_confirmation`、`detect_state_drift` 与 `AuditLogger`**：无需重复编写 TTL、防重放、防篡改、签名校验、降级与脱敏逻辑。
4. **复用退出码语义**：
   - `2`：入参非法或检测到 `--yes`/`--force` 绕过；
   - `4`：缺少确认门禁、未确认、回执无效、计划过期或已消耗；
   - `5`：安全策略拒绝、TOCTOU 状态漂移中止或权限不足。

### 最小跨技能复用示例（以 `linux-process` 受控 `SIGTERM` 为例）

```python
from pathlib import Path
import plan_confirm as pc

store = pc.PlanStore(Path("~/.local/state/openkylin-skills/linux-process").expanduser())
audit = pc.AuditLogger(store.state_dir / "audit.jsonl")

# 1) Plan 阶段：绑定进程快照（pid + start_time_ticks + uid + comm），防止 PID 复用
plan = store.create_plan(
    skill="linux-process",
    action="sigterm",
    scope="user",
    target="pid:4242",
    pre_snapshot={"pid": 4242, "start_ticks": 987654, "uid": 1000, "comm": "worker"},
    risk_level="medium",
    impact_summary="向 PID 4242 (worker) 发送 SIGTERM",
    manual_command=["kill", "-TERM", "4242"],
    ttl_seconds=120,
)

# 2) Execute 阶段：在排他锁内完成防重放、TTL、宿主回执验签与 TOCTOU 漂移复核
with store.exclusive_lock():
    saved = store.load_plan(plan["plan_id"])
    store.check_pending_and_fresh(saved)
    confirm = pc.verify_host_receipt(saved, host_receipt, store)
    diffs = pc.detect_state_drift(saved["pre_snapshot"], read_proc_snapshot(4242), ("pid", "start_ticks", "uid"))
    if diffs:
        raise pc.PlanConfirmError("E_STATE_DRIFT", "目标进程身份已漂移", exit_code=5)
    saved["status"] = "consumed"
    store.update_plan(saved)
# 3) 执行 pidfd_send_signal(SIGTERM) → 回读进程终态 → audit.append(...)
```
