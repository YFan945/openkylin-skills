# openKylin 社区贡献技能集

帮助自动化处理 openKylin 社区日常工作的技能。

---

## 📁 技能分类

### 编译平台
| 技能名称 | 功能描述 | 状态 |
|----------|----------|------|
| `proposed-monitor` | PROPOSED 分支编译状态监控 | ✅ 已完成 |
| `community-build-check` | 编译失败包分析 | ⏳ 待开发 |

### Issue 管理
| 技能名称 | 功能描述 | 状态 |
|----------|----------|------|
| `community-issue-query` | Issue 查询与统计 | ⏳ 待开发 |
| `community-issue-classify` | Issue 分类与打标签 | ⏳ 待开发 |
| `community-issue-assign` | Issue 指派与分配 | ⏳ 待开发 |

### PR/代码审查
| 技能名称 | 功能描述 | 状态 |
|----------|----------|------|
| `community-pr-review` | PR 审核与 CI 检查汇总 | ⏳ 待开发 |
| `community-pr-merge` | PR 合并管理 | ⏳ 待开发 |

### 仓库管理
| 技能名称 | 功能描述 | 状态 |
|----------|----------|------|
| `community-repo-permission` | 仓库权限申请与管理 | ⏳ 待开发 |
| `community-repo-create` | 仓库创建与初始化 | ⏳ 待开发 |
| `community-branch` | 分支操作与保护规则 | ⏳ 待开发 |
| `community-upstream-patch` | 向上游提交 Patch | ✅ 已完成 |

### 版本发布
| 技能名称 | 功能描述 | 状态 |
|----------|----------|------|
| `community-release-note` | Release Note 生成 | ⏳ 待开发 |
| `community-version-compare` | 版本对比与变更分析 | ⏳ 待开发 |

### SIG 管理
| 技能名称 | 功能描述 | 状态 |
|----------|----------|------|
| `community-sig-info` | SIG 信息查询 | ⏳ 待开发 |
| `community-sig-contributor` | 贡献者统计 | ⏳ 待开发 |

---

## 📊 技能统计

| 分类 | 数量 | 已完成 |
|------|------|--------|
| 编译平台 | 2 | 1 |
| Issue 管理 | 3 | 0 |
| PR/代码审查 | 2 | 0 |
| 仓库管理 | 4 | 1 |
| 版本发布 | 2 | 0 |
| SIG 管理 | 2 | 0 |
| **总计** | **15** | **2** |

---

## 🛠️ 开发指南

每个技能目录结构：
```
community-xxx/
├── SKILL.md           # 技能说明（主文件）
├── config.json        # 配置参数
└── references/        # 参考资料
```
