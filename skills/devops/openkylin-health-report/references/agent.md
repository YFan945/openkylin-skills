# Astron Agent 工作流配置

流程为：开始 → 生成巡检报告 → 结束。工具节点调用本机服务，服务用官方原生 RPA 执行器运行两项自定义动作。没有模型节点，不需要模型密钥。

## 允许本机服务地址

当前版本默认拦截私网工具地址。由部署管理员将巡检服务所在的**单个 IP** 加入允许列表，保留其他规则。

1. 在 `astron_console.config_info` 新增配置：`category=IP_WHITE_LIST`、`code=openkylin_health_bridge`、`value=虚拟机IP`、`is_valid=1`。字段及语义见上游 `V1.43__add_ip_white_list_config.sql`。
2. 为 Compose 的 `core-link` 添加下方覆盖配置，重新创建该服务。

```yaml
services:
  core-link:
    environment:
      IP_WHITE_LIST: "填写虚拟机IP"
```

不要开放整段内网地址或关闭全局地址检查。

## 创建工具

在 Agent 工具管理中创建 HTTP 工具：

| 配置 | 值 |
| --- | --- |
| 名称 | `openkylin_health_report` |
| 描述 | 通过 AstronRPA 原生执行器只读检查 openKylin，生成本地巡检报告 |
| 地址 | `http://虚拟机IP:18765/inspect` |
| 方法 | POST |
| 输入参数 | 无 |
| 服务认证位置 | Header |
| 参数名 | Authorization |
| 参数值 | `Bearer ` 后接本机生成的巡检服务密钥 |
| 输出 | `summary`：string；`artifact_id`：string |

先调试获得摘要和报告编号，再保存工具。认证信息仅保存在本地平台。

## 创建工作流

1. 新建“麒麟巡检”工作流，保留开始节点的 `AGENT_USER_INPUT`。
2. 添加上述工具，节点名改为“生成巡检报告”。
3. 结束节点添加 string 输入 `summary` 和 `artifact_id`，分别引用工具同名输出。
4. 顺序连接三个节点。结束节点关闭流式输出，使用下方模板。

```text
{{summary}}
报告编号：{{artifact_id}}
请在本机报告目录中打开 report.html。
```

5. 保存、构建并试运行，输入“检查一下这台 openKylin”。按返回编号打开本机报告目录中的 `report.html`。

也可导入 [workflow.yaml](workflow.yaml)。这是实际成功运行后由平台导出的 DSL，已去除本地用户和应用标识。导入其他实例后，按依赖提示重新选择刚创建的工具，再保存构建；工具 ID 不可跨实例直接复用。

用户输入作为本轮请求入口，流程固定执行这组检查，不解析任意自然语言任务。原生动作记录保存在 `rpa-trace.json`。
