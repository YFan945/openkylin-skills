# 开发运维技能集

与 openKylin 软件开发、CI/CD、自动化运维相关的技能。

---

## 📁 技能分类

### 编译构建
| 技能名称 | 功能描述 | 状态 |
|----------|----------|------|
| `devops-dpkg-build` | dpkg-buildpackage 编译打包（预检、dry-run、构建、日志失败归类） | ✅ 已完成 |
| `devops-cmake` | cmake 构建系统 | ⏳ 待开发 |
| `devops-make` | makefile 使用 | ⏳ 待开发 |
| `okbs-build-checker` | OKBS 编译状态查询 | ✅ 已完成 |

### CI/CD
| 技能名称 | 功能描述 | 状态 |
|----------|----------|------|
| `devops-github-actions` | GitHub Actions workflow | ⏳ 待开发 |
| `devops-gitlab-ci` | GitLab CI 配置 | ⏳ 待开发 |
| `devops-jenkins` | Jenkins 任务配置 | ⏳ 待开发 |

### 容器
| 技能名称 | 功能描述 | 状态 |
|----------|----------|------|
| `devops-docker-build` | Docker 镜像构建 | ⏳ 待开发 |
| `devops-docker-run` | 容器管理 | ⏳ 待开发 |
| `devops-kubernetes` | K8s 部署管理 | ⏳ 待开发 |
| `openkylin-deploy-doctor` | openKylin Docker 部署诊断与修复（11 项自动检查 + 修复脚本） | ✅ 已完成 |

### 自动化脚本
| 技能名称 | 功能描述 | 状态 |
|----------|----------|------|
| `devops-shell-script` | Shell 脚本编写执行 | ⏳ 待开发 |
| `devops-python-script` | Python 自动化脚本 | ⏳ 待开发 |
| `devops-ansible` | Ansible 自动化运维 | ⏳ 待开发 |
| `openkylin-rpa-patrol` | openKylin 服务栈巡检（基于 **Astron 原生 RPA 执行引擎**，非手写脚本） | ✅ 已完成 |
| [openkylin-health-report](openkylin-health-report/SKILL.md) | Astron Agent 调用原生 RPA，只读巡检并生成本地健康报告 | ✅ 已完成 |

### 数据库
| 技能名称 | 功能描述 | 状态 |
|----------|----------|------|
| `devops-mysql` | MySQL 日常运维 | ⏳ 待开发 |
| `devops-postgresql` | PostgreSQL 日常运维 | ⏳ 待开发 |

### Web 服务
| 技能名称 | 功能描述 | 状态 |
|----------|----------|------|
| `devops-nginx` | Nginx 配置与调优 | ⏳ 待开发 |
| `devops-apache` | Apache 配置 | ⏳ 待开发 |

---

## 📊 技能统计

| 分类 | 数量 |
|------|------|
| 编译构建 | 4 |
| CI/CD | 3 |
| 容器 | 4 |
| 自动化脚本 | 5 |
| 数据库 | 2 |
| Web 服务 | 2 |
| **总计** | **20** |

---

## 🛠️ 开发指南

每个技能目录结构：
```
devops-xxx/
├── SKILL.md           # 技能说明（主文件）
├── config.json        # 配置参数
└── references/        # 参考资料
```
