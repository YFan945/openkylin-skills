# 如何为 openKylin-skills 贡献技能

本文档说明如何为 openKylin-skills 仓库添加新的技能，帮助 AI Agent 更好地服务 openKylin 社区。

---

## 🎯 可以贡献哪些技能

### 一、UKUI 桌面环境技能（已规划）

基于 UKUI Framework D-Bus 接口的桌面控制技能，详见 [UKUI接口技能规划](UKUI接口技能规划.md)。

| 技能方向 | 说明 |
|----------|------|
| 设备控制 | 亮度、音量、WiFi、蓝牙、电源模式 |
| UI 个性化 | 主题、壁纸、任务栏、字体 |
| 系统操作 | 快速启动、会话管理 |
| 文件能力 | 文件搜索 |
| 通知提醒 | 桌面通知、托盘管理 |

**贡献方式**：在 `skills/ukui/` 下创建对应的技能目录。

---

### 二、Linux 通用技能

与 openKylin/Linux 系统相关的通用能力，让 Agent 更好地操作 Linux 环境。

| 技能方向 | 说明 | 示例场景 |
|----------|------|----------|
| 系统信息查询 | 获取系统版本、内核、硬件信息 | "查一下当前系统版本" |
| 包管理 | apt/dnf/yum 包查询、安装、升级 | "帮我安装 nginx" |
| 服务管理 | systemd 服务启停、状态查看 | "重启一下 ssh 服务" |
| 用户管理 | 用户创建、权限分配、sudo 配置 | "添加一个新用户" |
| 磁盘管理 | 分区、挂载、磁盘使用查看 | "查看各分区使用情况" |
| 网络诊断 | IP 地址、路由、DNS、网络连通性 | "检查网络是否正常" |
| 日志分析 | systemd journal、syslog 查看分析 | "查看最近的登录日志" |
| 进程管理 | 进程查看、杀进程、优先级调整 | "找出占用内存最多的进程" |
| 定时任务 | crontab 配置、定时脚本 | "设置每天凌晨备份" |
| 防火墙 | iptables/ufw 规则配置 | "开放 80 端口" |

---

### 三、openKylin 社区贡献技能

帮助自动化处理 openKylin 社区日常工作的技能。

| 技能方向 | 说明 | 示例场景 |
|----------|------|----------|
| PROPOSED 分支监控 | 监控编译状态、统计失败包 | [已有技能](https://gitee.com/openkylin/openkylin-skills/tree/master/skills/proposed-monitor) |
| Issue 管理 | 自动分类、打标签、汇总统计 | "帮我统计下各 SIG 的 issue 数量" |
| PR 审核 | 代码审查、CI 检查结果汇总 | "查看这个 PR 的测试情况" |
| 仓库管理 | 权限申请、仓库创建、分支操作 | "帮我申请 XX 仓库权限" |
| 版本发布 | 发行版信息整理、版本对比 | "对比一下两个版本的变化" |

---

### 四、开发运维技能

与 openKylin 软件开发、CI/CD、自动化运维相关的技能。

| 技能方向 | 说明 | 示例场景 |
|----------|------|----------|
| 编译构建 | dpkg-buildpackage、cmake、make 使用 | "帮我排查这个包编译失败的原因" |
| CI/CD | GitHub Actions、GitLab CI 配置 | "帮我写一个测试 workflow" |
| Docker | 镜像构建、容器管理 | "构建一个 openKylin 开发环境" |
| 自动化脚本 | Shell/Python 脚本编写与执行 | "写一个批量处理脚本" |
| 数据库 | MySQL/PostgreSQL 日常运维 | "查看数据库连接数" |
| Web 服务 | Nginx/Apache 配置与调优 | "配置一个反向代理" |

---

### 五、AI/LLM 相关技能

与 AI 大模型集成、Prompt 工程、Agent 架构相关的技能。

| 技能方向 | 说明 | 示例场景 |
|----------|------|----------|
| Prompt 模板 | 常用场景的 Prompt 最佳实践 | 生成各类文档的 Prompt |
| Agent 架构 | 多 Agent 协作、任务分配 | 设计复杂任务的 Agent 流程 |
| RAG 知识库 | 知识检索增强实现 | "帮我搭建 openKylin 文档 RAG" |
| API 集成 | 各大模型 API 调用封装 | 统一调用接口 |

---

### 六、特定领域技能

针对特定应用场景的垂直领域技能。

| 技能方向 | 说明 | 示例场景 |
|----------|------|----------|
| 文档写作 | 技术文档、Release Note、changelog | "帮我写这个版本的 Release Note" |
| 安全审计 | 漏洞扫描、日志安全分析 | "检查系统有无异常登录" |
| 性能调优 | CPU/内存/IO 性能分析 | "优化一下数据库查询性能" |
| 数据分析 | 日志统计、趋势图表生成 | "分析一下这周的错误日志" |
| 国际化 | i18n 翻译、locale 配置 | "帮我提取需要翻译的字符串" |

---

## 📁 技能目录结构

每个技能都是一个独立的目录，放在 `skills/` 下：

```
skills/
├── your-skill-name/           # 技能名称（小写字母+连字符）
│   ├── SKILL.md               # 技能说明（必需，主文件）
│   ├── config.json            # 配置参数（可选）
│   └── references/            # 参考资料（可选）
```

---

## 📝 SKILL.md 必需内容

```markdown
# 技能名称

## 技能描述
简要说明技能的功能和用途。

## 使用场景
- 场景1
- 场景2

## 执行流程
### 1. 步骤一
详细说明

## 依赖技能
- `skill-name`：说明

## 输出产物
1. 产物1

## 注意事项
1. 注意点1
```

---

## ✅ 添加步骤

1. 在 `skills/` 下创建技能目录
2. 编写 `SKILL.md`
3. 添加配置文件和参考资料（如需要）
4. 更新 README.md 的技能列表
5. 提交代码并提交 Pull Request

---

## 🎯 设计原则

1. **单一职责**：每个技能只做一件事
2. **文档完整**：SKILL.md 要让 AI Agent 能独立执行
3. **依赖明确**：清楚说明依赖的其他技能
4. **与 openKylin 相关**：优先贡献与 openKylin 社区相关的技能

---

## 🤝 贡献流程

1. **Fork 仓库**：Fork https://gitee.com/openkylin/openkylin-skills
2. **创建分支**：`git checkout -b skill/your-skill-name`
3. **添加技能**：按照本文档规范添加技能文件
4. **提交代码**：`git commit -m "添加 xxx 技能"`
5. **推送分支**：`git push origin skill/your-skill-name`
6. **创建 PR**：在 Gitee 上创建 Pull Request，等待审核

---

## 📋 技能命名规范

- 使用小写字母和连字符
- 技能名称要体现功能
- 参考现有命名：`proposed-monitor`、`ukui-brightness`

**推荐格式**：
- `openkylin-xxx`：openKylin 特定功能
- `ukui-xxx`：UKUI 桌面环境功能
- `linux-xxx`：Linux 通用功能
- `devops-xxx`：开发运维功能

---

## ❓ 遇到问题

- 查看 [UKUI接口技能规划](UKUI接口技能规划.md) 了解已有接口
- 查看 `skills/proposed-monitor/` 参考现有技能结构
- 在 Issue 中提问或联系维护者


---

## ❓ 遇到问题或需要帮助

### 反馈问题

如果你在使用技能时遇到问题，欢迎通过以下方式反馈：

1. **提 Issue**（推荐）
   - 访问 https://gitee.com/openkylin/openkylin-skills/issues
   - 点击「新建 Issue」
   - 选择合适的问题类型：
     - 🐛 **Bug 报告**：技能无法正常使用、功能异常
     - 💡 **功能建议**：希望添加新技能或改进现有技能
     - ❓ **问题咨询**：使用过程中的疑问
   - 描述清楚问题现象、期望行为、环境信息

2. **联系维护者**
   - 通过 Issue @ 维护者
   - SIG：AutonomousAgent（智能体自治）

### Issue 模板

```markdown
## 问题描述
描述你遇到的问题

## 复现步骤
1.
2.
3.

## 期望行为
你期望的结果

## 环境信息
- 系统版本：
- Agent 版本：
- 相关技能：

## 截图/日志
如有截图或错误日志，请附上
```

### 建议反馈

如果你希望贡献新技能但不确定是否合适，可以先提 Issue 讨论：
- 💡 发一个「功能建议」类型的 Issue
- 说明你的想法和使用场景
- 维护者会给你反馈

---

## 📞 联系方式

- **仓库地址**：https://gitee.com/openkylin/openkylin-skills
- **Issue 反馈**：https://gitee.com/openkylin/openkylin-skills/issues
- **维护 SIG**：AutonomousAgent（智能体自治）
