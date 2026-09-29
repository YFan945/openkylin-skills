# 验证记录

测试时间：2026-09-30；openKylin 3.0 x86_64，VMware 虚拟机。

| 项目 | 结果 |
| --- | --- |
| Astron Agent 本地部署及登录 | 通过，首页及认证服务可访问 |
| Skillhub 本地部署 | 通过，五个服务健康 |
| 原生 RPA | 官方 `CustomBdb` 加载流程，`atomicMg` 执行两个动作 |
| Agent 工作流 | 构建成功；开始、工具、结束节点执行完成，返回新报告编号 |
| Skillhub 0.1.0 发布与安装 | PUBLISHED；下载到新目录后完成原生巡检 |
| 0.2.0 功能测试 | 11 项单元及接口测试在 openKylin 上通过 |
| 报告 | 实际运行结果为 4 项正常、3 项需要关注；数值随系统状态变化 |

原生环境：Python 3.13.15，executor 1.0.2，actionlib / baseline 1.0.1。执行器 `bdb.py` 摘要：`be148636dff185e4b8fddbcfedce0a0769b6f1389ad9827bac43ccd0145f207a`。

11 项测试覆盖：命令失败、超时、旧更新缓存、日志权限受限、错误系统、HTML 转义、未认证访问、非法参数、并发冲突、原生执行失败和执行超时。运行方法见部署文档。

`preview.png` 是 openKylin 内 Firefox 对实际 HTML 报告的截图。

## 验证边界

- 只实测 openKylin 3.0 x86_64；其他版本及架构尚未验证。
- Agent 使用工具节点调用本机原生执行器，不使用完整桌面设计器或 RPA 服务器调度。
- SHA-256 文件用于对照文件完整性，不提供第三方签名或防伪认证。
- 报告统计当前账号可见的系统状态，不等同于系统无故障或安全审计结论。

## 0.2.0 发布验收方法

发布后从 Skillhub 下载到新目录，将服务路径切换至安装目录，再从 Agent 运行并保存返回记录。使用返回编号核对 `report.json`、`rpa-trace.json` 与 `sha256.json`；详细步骤见 [Skillhub 文档](skillhub.md)。
