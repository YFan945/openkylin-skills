# Linux 通用技能集

中文 | [English](README.en.md)

与 openKylin/Linux 系统相关的通用能力，让 Agent 更好地操作 Linux 环境。

---

## 📁 技能分类

### 系统信息
| 技能名称 | 功能描述 | 状态 |
|----------|----------|------|
| `linux-system-info` | 获取系统版本、内核、硬件信息 | ⏳ 待开发 |
| `linux-cpu-info` | CPU 信息查询 | ⏳ 待开发 |
| `linux-memory-info` | 内存使用情况 | ⏳ 待开发 |

### 包管理
| 技能名称 | 功能描述 | 状态 |
|----------|----------|------|
| `linux-apt` | apt 包查询、安装、升级、清理与健康巡检（变更前模拟+确认） | ✅ 已完成 |
| `linux-dnf` | dnf/yum 包管理 | ⏳ 待开发 |

### 服务管理
| 技能名称 | 功能描述 | 状态 |
|----------|----------|------|
| [linux-systemd](linux-systemd/SKILL.md) | systemd 服务只读巡检与基于 Plan-Confirm 安全框架的受控启停/重启/重载 | ✅ 已完成（openKylin 3.0 虚拟机 42 项测试 + KylinBot 端到端全过） |
| `linux-service` | 传统 init.d 服务管理 | ⏳ 待开发 |

### 用户与权限
| 技能名称 | 功能描述 | 状态 |
|----------|----------|------|
| `linux-user-management` | 用户创建、权限分配 | ⏳ 待开发 |
| `linux-sudo` | sudo 配置与管理 | ⏳ 待开发 |

### 磁盘与存储
| 技能名称 | 功能描述 | 状态 |
|----------|----------|------|
| [linux-disk-usage](linux-disk-usage/SKILL.md) | 只读查询磁盘容量和 inode，定位高占用目录与文件 | ✅ 已完成 |
| `linux-mount` | 分区挂载管理 | ⏳ 待开发 |
| `linux-lvm` | LVM 逻辑卷管理 | ⏳ 待开发 |

### 网络
| 技能名称 | 功能描述 | 状态 |
|----------|----------|------|
| [linux-network-diagnosis](linux-network-diagnosis/README.md) | 只读检查接口、地址、路由及 DNS，可探测指定目标 | 已在 openKylin 虚拟机验证 CLI |
| `linux-firewall` | iptables/ufw 防火墙配置 | ⏳ 待开发 |

### 硬件控制
| 技能名称 | 功能描述 | 状态 |
|----------|----------|------|
| `linux-blaze-fan` | EC 风扇调速（炽风）——探接口、定方案、指数曲线控温 | ✅ 已完成 |

### 日志与监控
| 技能名称 | 功能描述 | 状态 |
|----------|----------|------|
| [linux-log-analysis](linux-log-analysis/SKILL.md) | 只读分析 systemd journal、syslog 和登录事件 | ✅ 已完成 |
| `linux-process` | 进程查看、杀进程 | ⏳ 待开发 |
| [linux-process-sampling](linux-process-sampling/SKILL.md) | 进程树内存与活动采样、线程等待和资源组限流核验 | ✅ 已完成 |
| `linux-cron` | crontab 定时任务 | ⏳ 待开发 |

### 浏览器与网页
| 技能名称 | 功能描述 | 状态 |
|----------|----------|------|
| `linux-browser-control` | 浏览器自动化控制（截图、读取、JS 执行） | ✅ 已完成 |

### 桌面图形
| 技能名称 | 功能描述 | 状态 |
|----------|----------|------|
| `openkylin-shot-guard` | 截图守卫：拦截黑屏/不落盘/重复图/窄条四类失败（Wayland 双屏适配） | ✅ 已完成 |

### 桌面会话与无人值守 RPA
| 技能名称 | 功能描述 | 状态 |
|----------|----------|------|
| `linux-capture-injection-probe` | 截图/注入通道探测（grim/xwd、wtype/ydotool、合成器识别、--probe-live） | ✅ 已完成 |
| `linux-session-health-check` | 无人值守会话健康门禁：活性/锁屏判定、失活 loginctl activate 恢复 | ✅ 已完成 |
| `linux-ui-visual-verify` | 操作后截图取证与 yes/no/uncertain 视觉断言、证据留痕 | ✅ 已完成 |
| `astron-rpa-linux-runbook` | AstronRPA 在 openKylin/Linux 的部署与原子能力 A/B/C/D 分级手册 | ✅ 已完成 |

---

## 📊 技能统计

| 分类 | 数量 |
|------|------|
| 系统信息 | 3 |
| 包管理 | 2 |
| 服务管理 | 2 |
| 用户与权限 | 2 |
| 磁盘与存储 | 3 |
| 网络 | 2 |
| 硬件控制 | 1 |
| 日志与监控 | 4 |
| 浏览器与网页 | 1 |
| 桌面图形 | 1 |
| 桌面会话与无人值守 RPA | 4 |
| **总计** | **25** |

---

## 🛠️ 开发指南

每个技能目录结构：
```
linux-xxx/
├── SKILL.md           # 技能说明（主文件）
├── config.json        # 配置参数
└── references/        # 参考资料
```

开发步骤：
1. 在此目录下创建技能子目录
2. 编写 `SKILL.md`
3. 更新本文件的状态
