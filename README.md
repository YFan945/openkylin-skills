# openKylin Skills 仓库

用于存放 openKylin 社区相关的技能（Skill）文档和工具，供 AI Agent 自动化执行各类任务。

---

## 📁 目录结构

```
openkylin-skills/
├── README.md                          # 本文件
├── skills/                            # 技能目录
│   ├── proposed-monitor/              # PROPOSED 分支监控技能
│   │   ├── SKILL.md                   # 技能说明（主文件）
│   │   ├── config.json                # 配置参数
│   │   └── references/                # 参考资料
│   │       └── record_template.md     # 记录文件模板
│   ├── linux-kernel-tracker/          # Linux 内核追踪技能（示例）
│   ├── issue-manager/                 # Issue 管理技能（示例）
│   └── .../                           # 其他技能
└── docs/                              # 文档
    ├── how-to-add-skill.md            # 如何添加新技能
    └── UKUI接口技能规划.md             # UKUI 接口技能规划文档
```

---

## 🛠️ 已有技能

| 技能名称 | 功能描述 | 依赖 |
|----------|----------|------|
| `proposed-monitor` | 监控 PROPOSED 分支编译状态，统计各架构编译结果 | agent-browser |

---

## 📖 如何使用技能

### 1. 安装
将对应的技能目录复制到 AI Agent 的技能目录下。

### 2. 调用
```python
skill_load("proposed-monitor")
```

### 3. 定时执行
通过 Calendar 创建定时任务，在 description 中引用技能。

---

## 🤝 如何贡献新技能

请参考 [如何添加新技能](docs/how-to-add-skill.md)。

---

## 📚 规划文档

| 文档 | 描述 |
|------|------|
| [UKUI接口技能规划](docs/UKUI接口技能规划.md) | 基于 UKUI Framework D-Bus 接口的技能规划，涵盖设备控制、UI个性化、系统操作、文件能力等模块 |

---

## 📜 许可证

MulanPSL-2.0（木兰宽松许可证第2版）

Copyright (c) 2026 kiber234324

Licensed under the Mulan PSL v2.
You may obtain a copy of Mulan PSL v2 at:
http://license.coscl.org.cn/MulanPSL2

THIS SOFTWARE IS PROVIDED ON AN "AS IS" BASIS, WITHOUT WARRANTIES OF ANY KIND, EITHER EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO NON-INFRINGEMENT, MERCHANTABILITY OR FIT FOR A PARTICULAR PURPOSE.

---

## 👥 维护者

- SIG: AutonomousAgent（智能体自治）
- Maintainer: kiber234324
