---
name: openkylin-rpa-patrol
description: 用 iflytek Astron 原生 RPA 引擎巡检 openKylin 上的服务栈（astron-rpa / Astron Agent），HTTP 探测健康接口并产出结论。当需要确认本机 Astron 相关服务是否存活、排查部署是否成功、或演示国产 Linux 上原生 RPA 能力时使用。区别于手写脚本方案，本技能的全部动作由官方 astronverse-executor 执行。
version: 1.0.0
license: MulanPSL-2.0
---

# openKylin 服务栈巡检（原生 RPA 实现）

## 这个技能做什么

在 **openKylin（国产 Linux）** 上，用 iflytek Astron RPA 的**原生执行引擎**自动巡检
Astron 服务栈，替代人工逐个 `curl` 的健康检查：

1. 探测 astron-rpa 健康检查接口，判断是否返回官方认可的 `900001 unauthorized`
2. 探测 Astron Agent 控制台，确认 HTTP 可达
3. 汇总巡检结论

对应赛事方向：**系统健康巡检**（自动检查服务状态并生成报告）。

### 为什么值得做成 RPA 技能

Astron RPA 官方 `FAQ.zh.md` 明确写着**"开源版本客户端目前仅支持 Windows 系统"**。
本技能证明：限制只存在于**可视化设计器**，**执行引擎本身可以在 openKylin 上运行**。
技能绕过设计器，走「服务端 + OpenAPI + 执行器」链路，全部动作由官方
`astronverse-executor` 真实执行，不是用 Python 模拟出来的。

## 使用方式

```bash
bash scripts/run_patrol.sh
```

成功时输出：

```
执行日志: end: ExecuteStatus.SUCCESS.{}
✅ 巡检流程执行成功
```

### 自定义巡检目标

编辑 `scripts/patrol_flow.json`，增删 `steps` 即可。每个 step 对应一个官方原子能力：

```json
{
  "id": "step-010",
  "key": "Network.http_request",
  "title": "探测 astron-rpa 健康检查接口",
  "inputList": [
    {"key": "url",          "value": [{"type": "str", "value": "http://127.0.0.1:32742/..."}]},
    {"key": "request_type", "value": [{"type": "python", "value": "..."}]}
  ],
  "outputList": []
}
```

> ⚠️ 编排参数有严格类型规则，改动前**必读**
> [`references/atom-params.md`](references/atom-params.md)，
> 否则会遇到 `NameError: RequestType is not defined`、
> `sequence item 0: expected str instance, list found` 等报错。

## 运行环境要求

| 组件 | 说明 |
|---|---|
| 操作系统 | openKylin 3.0 / 银河麒麟等国产 Linux（x86_64） |
| astron-rpa 服务端 | 11 个容器（本技能默认其已在 32742 端口就绪） |
| Python | 3.13+（执行器要求） |
| 执行器 | `astronverse-executor`，本技能默认装在 `~/rpa-executor-venv` |
| X11 | **不需要**。原子能力选用 Network / DataProcess 等纯逻辑组件，未引入 pyautogui |

### 可选环境变量

```bash
RPA_VENV_PY=~/rpa-executor-venv/bin/python   # 执行器 Python
RPA_GATEWAY=.../rpa-run/gateway.py           # 本地网关模板
RPA_ATOMS=.../rpa-run/atoms.json             # 官方原子定义（344 个）
RPA_PROJECT_ID=openkylin-rpa-patrol          # 工程 ID
```

## 文件说明

| 文件 | 作用 |
|---|---|
| `scripts/patrol_flow.json` | 巡检流程定义（官方原子能力编排） |
| `scripts/run_patrol.sh` | 运行器：生成网关实例 → 启动 → 调用官方执行器 → 判定结果 |
| `references/atom-params.md` | 原子参数类型规则与三个必踩坑（改动流程前必读） |
| `preview.png` | 流程执行结果预览 |

### 关于本地网关

执行器通过 `HttpStorage` 向 `http://127.0.0.1:13159/api/robot/*` 拉取工程与流程数据，
该网关**官方由 Windows 客户端提供**。本技能用 Python 标准库实现了等价的本地网关
（`run_patrol.sh` 运行时按流程定义动态生成），数据源是 astron-rpa **自带的官方初始化数据**
（表 `c_atom_meta_new`，344 个原子定义），未编造任何内容。

## 已验证

- 2026-09-13：3 步流程在 openKylin 3.0 上执行成功，`ExecuteStatus.SUCCESS`
- 所用原子：`Network.http_request` ×2、`DataConvertProcess.other_to_str` ×1
- 执行环境无 X11 依赖（`pyautogui` 未安装）

## License

MulanPSL-2.0
