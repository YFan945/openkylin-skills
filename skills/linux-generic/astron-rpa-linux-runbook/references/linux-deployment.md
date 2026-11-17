# 在 openKylin 上落地 Astron Agent + AstronRPA（无人值守场景）

基于官方开源仓库（2026-09-28 主分支）与官方部署文档整理，聚焦 openKylin
2.0 无人值守/自动化测试场景。安装命令以官方文档与仓库当前文件为准，部署前
请重读对应版本的 README/部署指南。

## 1. 组件架构

| 组件 | 角色 | 必要性 |
|------|------|--------|
| Casdoor | 认证/SSO | 必需 |
| AstronAgent 核心服务集群（console + workflow/plugin 等后端） | 智能体工作流编排；含 `core/plugin/rpa` 与 RPA 服务通信 | 必需 |
| AstronRPA 服务端（docker/astronAgent/astronRPA 的 compose include） | 流程/原子的调度、资源与鉴权后端，nginx 入口 | RPA 能力必需 |
| RagFlow | 知识库检索 | 可选 |
| AstronRPA **Python engine**（astron-rpa 仓库 `engine/`） | 桌面侧执行器：300+ 原子的实际运行处（截图/键鼠/CV/命令…） | 桌面自动化必需 |

关键区分：**RPA 服务端是容器化基础设施，可以跑在 Linux 上；Python engine
是桌面执行端**，在目标图形会话中运行，真正操作屏幕与输入设备。无人值守场景
的所有 Wayland 适配问题都发生在 engine 这一侧。

## 2. 服务端部署（官方 compose 路径）

官方文档：`astron-agent/docs/zh/DEPLOYMENT_GUIDE_WITH_AUTH_RPA.md`。

```bash
git clone https://github.com/iflytek/astron-agent.git
cd astron-agent/docker/astronAgent
install -m 600 .env.example .env          # 按文档填写 HOST_BASE_ADDRESS 等
# include 已集成 Casdoor 与 astronRPA 后端
python3 scripts/verify_security_contract.py \
  --compose-file docker-compose-with-auth-rpa.yaml
docker compose -f docker-compose-with-auth-rpa.yaml up -d
```

入口（默认值，见官方文档）：

- 控制台：`http://localhost/`；
- Casdoor：`http://localhost:8000`（官方文档给出的默认管理员账户/弱口令仅用于
  初始登录，**部署后必须立即修改**）；
- RPA 后端：`http://localhost:32742`；
- RagFlow（可选）：`http://localhost:18080`。

部署主机建议与桌面执行主机分离时的注意事项：时间同步、网络可达性、鉴权
配置；无人值守网络中不要把 MinIO 等存储端点直接暴露到不可信网络（官方 compose
默认仅绑定回环地址，保持该默认）。

## 3. Python engine 在 openKylin 桌面端运行

engine 位于 `astron-rpa/engine/`，Python 3.13+，使用 uv 管理依赖；原子按
`astronverse-*` 组件分包（见 [原子能力分级](atom-capability-matrix.md)）。

在 openKylin 2.0 桌面会话中：

1. 准备 Python 3.13+ 与 uv（发行版自带 Python 版本不足时，按官方构建文档
   `BUILD_GUIDE.zh.md` 安装，不污染系统 Python）；
2. 同步 engine 依赖后，按仓库 `engine/README*` 与 `main.py` 的启动方式运行；
3. 先用 `linux-capture-injection-probe` 探测桌面会话通道，再决定使用原生
   原子还是替换通道：
   - `System.screen_shot`（Linux 调 scrot）只在 X11 可用；Wayland 用
     `System.run_command` 执行 grim；
   - `Gui.*`（Linux 回退 pynput）只在 X11 可用；Wayland 用 wtype/ydotool；
4. 自动化代理建议以**登录会话内的 systemd 用户服务**运行（具备 seat 与
   `XDG_RUNTIME_DIR`），而不是 root 的 cron/容器进程——后者没有图形 seat，
   无法截图也无法被 `loginctl activate` 恢复。

## 4. 用 Script.module 挂自定义能力（本套件脚本的挂载方式）

`Script.module`（`Script.process` 同族）的加载契约来自 engine 源码
`components/astronverse-script/.../script.py`：

1. 通过 `importlib.import_module(path, package)` 导入外部模块；
2. 模块必须定义可调用的 `main`，否则报"模块未定义 main 函数"；
3. v2 形式用 `inspect.signature(main)` 解析入参，由流程变量按名传入；
4. 返回值按 out 参数声明映射回流程变量。

本套件三个脚本均满足该契约：

| 脚本 | main 签名（要点） |
|------|-------------------|
| `linux-session-health-check/scripts/session_guard.py` | `main(session="", user="", recover=False, lock_mode="agent", ...)` → 结果 dict |
| `linux-capture-injection-probe/scripts/probe_channels.py` | `main(probe_live=False)` → 通道矩阵 dict（含 `exit_code`） |
| `linux-ui-visual-verify/scripts/visual_verify.py` | `main(action="capture", root="evidence", case=..., ...)` |

在 Astron Agent 工作流中，RPA 节点调用上述模块；在 Agent 智能体编排中，
也可由 Agent 直接以命令行调用同一脚本——两条路径共用一份逻辑。

## 5. Wayland 无人值守的三个必处理项

1. **截图通道**：scrot→grim（wlcom/wlroots）；合成器非 wlroots 时走
   DBus/portal（portal 可能弹授权，需预置）；
2. **注入通道**：pynput/xdotool→wtype（virtual-keyboard）/ydotool
   （/dev/uinput，配 ydotoold 与设备权限）；
3. **会话活性**：VT 切换/锁屏/休眠后 Active=no，logind 暂停设备并 revoke
   evdev 描述符，注入静默失效——每次关键操作前跑会话门禁，失活用
   `loginctl activate` 恢复，注入方重开设备句柄。

## 6. 多架构边界

- 官方 `docs/RISCV64.md`：`linux/riscv64` 当前仅支持服务端 resource-service
  镜像；ai-service/openapi-service 的 Python 3.13 原生依赖、robot-service/
  rpa-auth、完整 compose 栈与 **Windows 桌面客户端/自动化引擎均未在 RISC-V
  验证**；
- 本套件脚本为纯标准库 Python，架构无关；但 engine 第三方原生依赖
  （OpenCV/NumPy 等）在 ARM64/RISC-V/LoongArch 的可用性需逐机验证，
  技能 config 中多架构标注为"设计兼容、待真机回归"。

## 7. 官方资料

- Astron Agent（Apache-2.0）：<https://github.com/iflytek/astron-agent>
- AstronRPA（Apache-2.0）：<https://github.com/iflytek/astron-rpa>
- 讯飞开源项目索引：<https://opensource.iflytek.com/projects>
- SkillHub（技能注册中心，SKILL.md 技能包协议）：<https://gitee.com/i-flytek-op/skillhub>
- 部署指南（含认证+RPA）：仓库 `docs/zh/DEPLOYMENT_GUIDE_WITH_AUTH_RPA.md`

## 8. 安全注意

- 部署后立即修改 Casdoor 默认口令；平台 API 密钥只在控制台"平台账号管理"
  录入，不写入 compose/.env/技能文件；
- 技能与流程导出前脱敏（官方 TEMPLATE 明确要求清除 API key/token/个人
  端点/OSS URL/手机号）；
- 本套件全部脚本默认只读；激活会话/解锁等写操作必须显式开关；
- 证据截图本地留存、不入库，分享前裁剪敏感信息。

## 9. openKylin 平台生态（可选，非本套件依赖）

- **KYSDK 系统能力 SDK（V3.0）**：提供 C/C++/D-Bus/Python/Java/HTTP 等
  形态的系统接口。与无人值守直接相关的是电源管理中的锁屏抑制
  `kdk_set_inhibit_lockscreen`/`kdk_un_inhibit_lockscreen`
  （`libkylockscreen.h`/`libpowermanager.so`，详见会话门禁技能
  `references/kysdk-lock-inhibit.md`），以及息屏超时/活动状态查询；
- **麒麟 AI SDK**：本地化的 OCR（文字识别）、语音识别/合成、向量化、
  文本生成、图像生成、主体/通用分割 C++ 接口。需要在执行机部署模型与
  SDK 运行时；适合"不能调用云端多模态、又需要机器视觉判读"的封闭环境，
  作为 `linux-ui-visual-verify` 视觉判读方的**可选本地化后端**。本套件
  脚本不直接依赖它，是否安装、模型从哪来以 openKylin 官方 SDK 文档与
  目标机版本为准。

## 10. 真机验证

本套件已在 openKylin 3.0（huanghe）x86_64 / UKUI Wayland（kylin-wlcom）
完成一轮只读真机验证，结果与遗留项见
[real-machine-verification.md](real-machine-verification.md)。
