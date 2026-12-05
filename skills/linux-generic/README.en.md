# Linux Generic Skills

[中文](README.md) | English

Generic capabilities related to openKylin/Linux systems, helping Agents operate Linux environments better.

---

## 📁 Skill Categories

### System Information
| Skill | Description | Status |
|----------|----------|------|
| `linux-system-info` | Get system version, kernel, and hardware info | ⏳ Planned |
| `linux-cpu-info` | CPU information query | ⏳ Planned |
| `linux-memory-info` | Memory usage | ⏳ Planned |

### Package Management
| Skill | Description | Status |
|----------|----------|------|
| `linux-apt` | apt package query, install, upgrade, cleanup and health check (simulate + confirm before changes) | ✅ Completed |
| `linux-dnf` | dnf/yum package management | ⏳ Planned |

### Service Management
| Skill | Description | Status |
|----------|----------|------|
| [linux-systemd](linux-systemd/README.en.md) | Read-only systemd service inspection and Plan-Confirm controlled start/stop/restart/reload | ✅ Completed (openKylin 3.0 VM 42/42 tests + KylinBot E2E passed) |
| `linux-service` | Legacy init.d service management | ⏳ Planned |

### Users and Permissions
| Skill | Description | Status |
|----------|----------|------|
| `linux-user-management` | User creation and permission assignment | ⏳ Planned |
| `linux-sudo` | sudo configuration and management | ⏳ Planned |

### Disk and Storage
| Skill | Description | Status |
|----------|----------|------|
| [linux-disk-usage](linux-disk-usage/README.en.md) | Read-only disk capacity and inode checks, with directory and file rankings | ✅ Completed |
| `linux-mount` | Partition mount management | ⏳ Planned |
| `linux-lvm` | LVM logical volume management | ⏳ Planned |

### Network
| Skill | Description | Status |
|----------|----------|------|
| [linux-network-diagnosis](linux-network-diagnosis/README.en.md) | Read-only interface, address, routing, and DNS checks with optional target probing | Verified CLI on openKylin VM |
| `linux-firewall` | iptables/ufw firewall configuration | ⏳ Planned |

### Hardware Control
| Skill | Description | Status |
|----------|----------|------|
| `linux-blaze-fan` | EC fan speed control (Blaze Fan) — probe interfaces, pick a method, exponential-curve temperature control | ✅ Completed |

### Logs and Monitoring
| Skill | Description | Status |
|----------|----------|------|
| [linux-log-analysis](linux-log-analysis/README.en.md) | Read-only analysis of systemd journal, syslog, and login events | ✅ Completed |
| `linux-process` | Process inspection and killing | ⏳ Planned |
| [linux-process-sampling](linux-process-sampling/README.en.md) | Sample process-tree memory and activity, thread waits, and cgroup limits | ✅ Completed |
| `linux-cron` | crontab scheduled tasks | ⏳ Planned |

### Browser and Web
| Skill | Description | Status |
|----------|----------|------|
| `linux-browser-control` | Browser automation control (screenshots, reading, JS execution) | ✅ Completed |

### Desktop Graphics
| Skill | Description | Status |
|----------|----------|------|
| `openkylin-shot-guard` | Screenshot guard: blocks black frames, missing files, duplicate frames and thin strips (Wayland dual-screen aware) | ✅ Completed |

### Desktop Session & Unattended RPA
| Skill | Description | Status |
|----------|----------|------|
| `linux-capture-injection-probe` | Capture/injection channel probe (grim/xwd, wtype/ydotool, compositor detection, --probe-live) | ✅ Completed |
| `linux-session-health-check` | Unattended session gate: active/locked detection, inactive loginctl activate recovery | ✅ Completed |
| `linux-ui-visual-verify` | Post-action screenshot evidence, yes/no/uncertain visual assertion, traceable records | ✅ Completed |
| `astron-rpa-linux-runbook` | AstronRPA deployment on openKylin/Linux and A/B/C/D atom capability grading handbook | ✅ Completed |

---

## 📊 Skill Statistics

| Category | Count |
|------|------|
| System Information | 3 |
| Package Management | 2 |
| Service Management | 2 |
| Users and Permissions | 2 |
| Disk and Storage | 3 |
| Network | 2 |
| Hardware Control | 1 |
| Logs and Monitoring | 4 |
| Browser and Web | 1 |
| Desktop Graphics | 1 |
| Desktop Session & Unattended RPA | 4 |
| **Total** | **25** |

---

## 🛠️ Development Guide

Directory structure for each skill:
```
linux-xxx/
├── SKILL.md           # 技能说明（主文件）
├── config.json        # 配置参数
└── references/        # 参考资料
```

Development steps:
1. Create a skill subdirectory under this directory
2. Write the `SKILL.md`
3. Update the status in this file
