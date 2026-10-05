# 本地 SkillHub 发布—安装端到端验证记录

> 适用：在局域网 openKylin 主机上完成"Astron Agent 开源版 + SkillHub 开源版
> 本地完整部署 + 自有技能发布 + CLI 安装 + 真机运行"的全链路自检。
> 本文为脱敏版：主机地址以 `<host>` 表示，口令以官方文档默认/部署时自填为准，
> 不含任何内网标识。验证时间 2026-09-29，平台 openKylin 3.0（huanghe）x86_64。

## 1. 部署形态

| 组件 | 形态 | 验证入口 |
|---|---|---|
| Astron Agent（含 Casdoor、核心服务、控制台） | 官方 `docker-compose-with-auth-rpa.yaml` | `http://<host>/` 200 |
| AstronRPA | 同一 compose（RPA openresty 网关） | `http://<host>:32742/health` → 200 `healthy` |
| SkillHub server/web/scanner + postgres16 + redis7 | 官方 `compose.release.yml` | web `http://<host>:3000/` 200；api `http://<host>:8080/actuator/health` → `{"status":"UP"}` |

局域网（非 localhost）访问需要两处配置（官方单机默认只面向 localhost）：

1. Astron `.env`：`HOST_BASE_ADDRESS=http://<host>`（控制台 OAuth issuer、
   Casdoor 回调基址随 `${HOST_BASE_ADDRESS}` 联动）；`CASDOOR_PORT` 若避让本机
   占用端口需同步修改；
2. Casdoor 应用 `astron-agent-app` 的 `redirectUris` 需包含
   `http://<host>/callback`，否则 OAuth 授权页报"重定向 URI 在许可跳转列表中
   未找到"。

## 2. 部署期真实问题与处置（可复现）

1. 容器镜像直连受限：为 dockerd 配置镜像加速；ghcr/quay 镜像可用
   `ghcr.<mirror>/<repo>`、`quay.<mirror>/<repo>` 拉取后 `docker tag` 回原名；
2. RPA 栈 bitnami/redis 在本机以只读配置启动报
   `Fatal error, can't open config file ... Permission denied`：
   用 `redis:7-alpine` 写 compose override（非特权、空 entrypoint、仅
   `redis-server --appendonly yes`、卷列表置空）合并启动；
3. RPA MinIO 某历史变体标签在各镜像站均 `manifest unknown`：
   改用官方同系列现行标签等价替代；
4. **SkillHub 上游配置缺口**：`.env.release.example` 未提供
   `SKILLHUB_DOWNLOAD_ANON_COOKIE_SECRET`，server 启动期抛
   `IllegalStateException: SKILLHUB_DOWNLOAD_ANON_COOKIE_SECRET is required`
   并反复重启；补一个随机 64 位十六进制值后正常。建议向 SkillHub 上游反馈
   补全示例变量。

> 资源提示：完整 Agent + RPA + SkillHub 栈含约 10 个 JVM 与多个数据库，
> 16GB 内存主机在服务全启阶段存在明显内存压力；建议 ≥16GB 内存并配备
> 充足 swap（实测 50GB swap 后全栈稳定，load 回落至 1 以下）。

## 3. 技能打包与发布

遵循 SkillHub 技能包协议（与 OpenSkills 互操作）：

- 目录：`<slug>/SKILL.md`（必需，frontmatter 含 `name`/`description`）
  + 可选 `references/ scripts/ assets/`；
- ZIP 根为单一根目录时服务端自动剥离该层；后缀白名单、单文件 1MB、
  总包 10MB、文件数 100 以内；
- Web 端 `控制台 → 发布 → 选择命名空间(@global) → 上传 ZIP → 确认发布`；
  发布后内置安全扫描器自动扫描，样例包实测 `verdict=SAFE`，
  版本进入 ACTIVE/已发布，技能市场立即可检索。

## 4. CLI 安装与真机运行（注册中心全链路）

CLI 为 `@astron-team/skillhub`（实测 0.1.12）。自托管注册中心必须**显式
`--registry`**，否则默认指向官方公共注册中心（搜索自有技能会 not found）：

```bash
export CLAWHUB_REGISTRY=http://<host>:8080          # 或每条命令带 --registry
npx @astron-team/skillhub search linux --registry http://<host>:8080
npx @astron-team/skillhub install linux-session-health-check \
    --registry http://<host>:8080 --dir ./.agent/skills
```

实测结果：

- `search linux` 正确返回发布到本地注册中心的 4 个技能（含 name/version/描述）；
- **复检（2026-10-04，PR #19 提交前）**：09-29 那批发布已不在架——全量技能列表（24 个）
  不包含 linux 4 技能，逐个查询详情均返回 400 "Skill not found"（不在架的根因未深究，
  不作推断）。当前在架（唯一）版本为 `20261004.092502` / `092505` / `092508` / `092511`
  （linux-capture-injection-probe / linux-session-health-check / linux-ui-visual-verify /
  astron-rpa-linux-runbook，versionId 31/32/33/34），包内容来自本仓库 HEAD
  （含 `f46c47f` 的 6 处缺陷修复与 `eae8760` 的 12 个测试），与 PR 分支一致；
- `install` 将包落盘到 `./.agent/skills/<slug>/`（SKILL.md、config.json、
  references、scripts、preview.png 与发布内容一致），市场卡片下载计数随之 +1；
- 直接运行安装后的脚本验证契约：
  - 在无图形环境变量的 SSH 会话中运行 `session_guard.py` →
    退出码 4（UNKNOWN），输出明确提示"请在目标会话环境运行"，
    **不对会话状态臆测**；
  - 同环境运行 `probe_channels.py` → 退出码 4，但 JSON 枚举仍正确识别
    合成器 `kylin-wlcom` 及 grim/ydotool 等通道（只读环境探测有效）。

## 5. 边界说明

- Agent 开源版控制台的"插件广场"是 Astron 自身插件体系，与 SkillHub 技能市场
  是两套目录；SkillHub 技能的标准消费路径是官方 CLI 安装到
  `.agent/skills/`（与 OpenSkills/Claude 目录约定互操作），再由 Agent/engine
  按目录发现。本套件的三脚本同时提供 `main(**kwargs)` 模块入口，可被
  AstronRPA `Script.module` 直接加载，两条路径共用一份逻辑。
- 控制台从其他主机访问时，除回调白名单外无需额外改动；全部服务监听
  0.0.0.0 对应端口，防火墙按实际环境放行。
