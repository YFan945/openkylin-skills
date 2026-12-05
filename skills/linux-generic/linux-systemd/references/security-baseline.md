# `linux-systemd` 安全基线（Security Baseline）

本文档定义了 `linux-systemd` 在 openKylin 2.0/3.0 与通用 Linux 环境下的安全边界、威胁防护措施、受保护服务清单与合规验收项。

---

## 1. 威胁模型与工程防线

| 威胁场景 | 风险后果 | 本技能工程防线 | 错误码 / 退出码 |
| --- | --- | --- | --- |
| **命令与选项注入** | 传入 `--root=/tmp`、`foo;id`、`../bar` 导致任意命令或越权参数执行 | 白名单子命令 + `subprocess.Popen(argv, shell=False)` + `--` 终结选项解析 + 严格 ASCII 正则拦截 `-` 开头、通配符和 shell 元字符 | `E_INVALID_ARGUMENT` (2) |
| **模型自传 `--yes` 绕过确认** | LLM 受提示词注入或幻觉自行批准重启关键服务 | 显式捕trap `-y`/`--yes`/`--force`/`--auto-approve` 并直接拒绝，绝不把模型布尔参数当作人类授权 | `E_MODEL_BYPASS_REJECTED` (2) |
| **无宿主确认门禁强行变更** | 在未集成审批 UI 的宿主里静默改动系统 | 自动降级为 `export_only`（只读 + 计划导出），`execute` 拒绝变更并返回 `manual_command` | `E_HOST_GATE_UNAVAILABLE` (4) |
| **确认回执重放 / 伪造 / 篡改** | 复用旧授权重启其他服务或重复触发重启 | 计划绑定 SHA-256 `plan_digest` 与 `snapshot_digest`；回执用宿主私有密钥 HMAC-SHA256 签名；单次消耗 `plan_id` + 持久化 `used_nonces.json` + 30–600s TTL | `E_CONFIRMATION_INVALID` / `E_CONFIRMATION_REPLAY` / `E_PLAN_ALREADY_USED` / `E_PLAN_EXPIRED` / `E_PLAN_TAMPERED` (4) |
| **TOCTOU 状态漂移** | 生成计划后、确认执行前服务已重启/换 PID/被改配置，造成误停或误杀新实例 | 执行前强制重新 `systemctl show`，逐项比对 `load_state`、`active_state`、`sub_state`、`main_pid`、`invocation_id`、`fragment_path`、`need_daemon_reload`，任一变化立即中止 | `E_STATE_DRIFT` (5) |
| **误停 openKylin 核心与桌面服务（含 Alias 绕过）** | 导致黑屏、桌面会话中断、SSH 断连、网络丢失或系统不可用 | 默认限定 `--scope user`；`system` 作用域默认拒绝非白名单服务；内置覆盖 openKylin/UKUI 与 Linux 基础服务的受保护黑名单（不可被白名单覆盖），并在读取 `systemctl show` 后对真实规范名（`Id`）及全部别名（`Names`）执行二次策略校验 | `E_PROTECTED_UNIT` / `E_UNIT_NOT_ALLOWED` (5) |
| **静默提权 / Polkit 挂死 / 密码泄露** | 非交互 Agent 卡在密码弹窗，或引导用户把密码发进对话日志 | 绝不调用 `sudo`/`pkexec`/`su`；所有 `systemctl` 命令固定携带 `--no-ask-password` 与 `--no-pager`；零密码索取与零密码存储 | `E_PERMISSION_DENIED` (5) |
| **挂死与大输出内存耗尽** | 异常服务阻塞或海量输出拖垮 Agent | 单步强制超时（默认 10s/15s，上限 30s），POSIX 进程组 `SIGKILL` 清理；stdout+stderr 合计硬上限 256 KiB | `E_TIMEOUT` / `E_OUTPUT_LIMIT` (1) |
| **策略配置损坏导致静默降级** | 管理员收紧的 `config.json` 发生语法错误或截断，若静默回退默认配置会放宽写权限 | `load_policy` 对存在但损坏/结构非法的 `config.json` 强制 fail-closed，直接拒绝执行 | `E_CONFIG_INVALID` (5) |
| **敏感信息泄露与终端注入** | 审计日志或错误摘要泄漏内网 IP、MAC、凭据或包含 ANSI 控制序列 | `sanitize_text` 自动剥离 ANSI/控制字符，脱敏非回环 IPv4、IPv6、MAC 及 `password/token/secret/api_key` 键值；状态目录 `0700`、计划与审计文件 `0600`；双阶段审计（`execution_started` + 终态）消除崩溃空窗 | N/A（全链路生效） |

---

## 2. 动作与作用域白名单基线

### 2.1 允许与禁止的动作边界

- **只读动作（无需确认）**：`status`、`list`、`verify-host`、`inspect-plan`。
- **受控写动作（强制 Plan-Confirm）**：仅限 `start`、`stop`、`restart`、`reload`。
- **明确排除的高危/持久化动作（v0.2 禁止）**：`enable`、`disable`、`mask`、`unmask`、`daemon-reload`、`daemon-reexec`、`kill`、`isolate`、`reboot`、`poweroff`、`edit`。这些操作涉及启动项持久化、强制发信号或全局状态切换，不在本技能写操作面内。

### 2.2 作用域基线（`config.json`）

| 作用域 | 只读查询 | 受控写变更默认策略 | 风险等级 |
| --- | --- | --- | --- |
| `user`（默认） | 允许 | 允许非受保护用户级 `.service` 走 Plan-Confirm（管理员也可将 `allow_unlisted_user_units` 设为 `false` 收紧为严格白名单） | `low`（start/reload）/ `medium`（stop/restart） |
| `system` | 允许 | **默认拒绝**（`allow_unlisted_system_units: false` 且 `system_unit_allowlist: []`）；仅管理员显式加入 `system_unit_allowlist` 且未命中受保护黑名单的服务方可规划变更 | `high` |

---

## 3. openKylin 受保护关键服务黑名单（Protected Units）

黑名单优先级**高于**任何白名单规则，命中即以 `E_PROTECTED_UNIT`（退出码 `5`）拒绝所有写操作：

1. **systemd 核心与总线**：`systemd-*`、`dbus*`、`polkit*`、`udevd*`、`user@*`、`user-runtime-dir@*`
2. **openKylin / UKUI 桌面、显示与用户态基础组件**：`ukui-*`、`kylin-wlcom*`、`kylin-session*`、`kylin-display*`、`kylin-greeter*`、`peony*`、`lightdm*`、`gdm*`、`sddm*`、`display-manager.service`、`pipewire*`、`pulseaudio*`、`gvfs-*`、`xdg-desktop-portal*`、`fcitx*`、`ibus*`
3. **网络与远程可达性**：`NetworkManager*`、`networkd-dispatcher*`、`wpa_supplicant*`、`ssh.service`、`sshd.service`、`ssh@*`、`sshd@*`、`openssh-server*`
4. **安全、日志与存储底座**：`firewalld*`、`ufw*`、`apparmor*`、`auditd*`、`rsyslog*`、`cron.service`、`getty*`、`serial-getty*`、`multipathd*`、`lvm2-*`、`cryptsetup*`

---

## 4. 文件系统与审计基线

- **状态目录**：默认 `~/.local/state/openkylin-skills/linux-systemd`（测试可通过 `OPENKYLIN_SKILL_STATE_DIR` 隔离），目录权限 `0700`。
- **计划文件**：`plans/<plan_id>.json`，通过 `O_NOFOLLOW` + 原子 `os.replace` 写入，权限 `0600`；生成新计划时自动清理超过 24 小时保留期的陈旧终态/过期计划文件。
- **宿主密钥文件**：由 `OPENKYLIN_CONFIRM_SECRET_FILE` 指向；POSIX 下若权限允许组或其他用户读/写/执行（`mode & 0o077 != 0`），直接拒绝加载。**部署前提**：宿主进程须通过独立 UID 或工具沙箱隔离密钥文件读取权限，防止同 UID 下被提示词注入的 Agent 工具直接读取密钥。
- **审计日志**：`audit.jsonl`（权限 `0600`），每行一条脱敏 JSON，采用双阶段留痕（执行前落盘 `execution_started`，结束后落盘 `completed` / `partial_readback_mismatch` / `execution_failed` / `readback_failed`），记录 `plan_id`、`action`、`scope`、`unit`、`outcome`、`confirmation_channel`、`pre_active_state`、`post_active_state`、`recorded_at`，绝不写入明文密码、密钥、原始用户凭据或未脱敏 IP/MAC。
