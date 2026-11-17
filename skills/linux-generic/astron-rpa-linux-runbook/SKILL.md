---
name: astron-rpa-linux-runbook
description: 在 openKylin/Linux（含 UKUI Wayland/wlcom）部署与排障 Astron Agent + AstronRPA 的落地手册：服务端 compose 架构与端口、Python engine 运行方式、300+ 原生原子在 Linux 的 A/B/C/D 可用性分级（源码静态证据）、Script.module 的 main(**kwargs) 扩展契约、Wayland 下 scrot/pynput 失效与 grim/wtype/ydotool 替换、会话活性门禁、多架构边界。当需要在 openKylin 上安装 AstronRPA、判断某个 RPA 原子 Linux 是否可用、用 Script.module 扩展自定义 Python 模块、排查 Wayland 截图/键鼠失效、规划无人值守 RPA 执行机时使用。
metadata:
  openclaw:
    os: ["linux"]
x-astron-category: devops
x-astron-runtime: linux
---

# AstronRPA 在 openKylin/Linux 的落地手册

## 技能描述

AstronRPA 官方桌面客户端以 Windows 为主，engine 的部分原子在 Linux 只有
X11 通道，而 openKylin 2.0 默认 UKUI Wayland（wlcom，基于 wlroots）。本技能
把"开源仓库到底在 openKylin 上能怎么跑"整理成一份带来源、给边界、可执行的
落地手册，避免参赛/落地团队靠试错踩坑：

1. **部署**：Astron Agent + Casdoor + RPA 服务端 + 可选 RagFlow 的 compose
   架构、入口端口与安全基线；
2. **引擎**：Python engine（300+ 原子）在 openKylin 桌面会话的运行方式；
3. **能力分级**：25 个 engine 组件按源码证据给出 A（纯跨平台）/B（有 Linux
   路径但受 X11/外部依赖限制）/C（Windows 绑定）/D（云服务）分级；
4. **扩展契约**：`Script.module` 经 importlib 加载外部模块、调用
   `main(**kwargs)` 的确切规则；
5. **Wayland 三坑**：截图（scrot→grim）、注入（pynput→wtype/ydotool）、
   会话活性（Active=no 事件被 revoke，需 `loginctl activate`）；
6. **多架构边界**：官方 RISC-V 支持现状与本套件的架构无关性说明。

## 使用场景

- 在 openKylin 2.0 上首次部署 Astron Agent + RPA，规划无人值守执行机
- 写自定义 RPA 模块前，确认要用的原子在 Linux/Wayland 是否可用、替代是什么
- 排查"`System.screen_shot` 没报错但截图失败""`Gui.*` 按键无反应"
- 评估 ARM64/RISC-V/LoongArch 执行机可行性
- 作为本套件其他三个技能的背景知识与排障入口

## 内容索引

| 文档 | 内容 |
|------|------|
| [references/linux-deployment.md](references/linux-deployment.md) | 组件架构、compose 部署、engine 运行、Script.module 契约、多架构、安全 |
| [references/atom-capability-matrix.md](references/atom-capability-matrix.md) | 25 组件静态扫描数据、A/B/C/D 分级、关键原子落地结论、真机验证清单 |
| [references/unattended-patterns.md](references/unattended-patterns.md) | 三类技术用户的可抄模板：CI 夜班 GUI 回归、批量只读巡检、Script.module 原生集成（含 KYSDK 锁屏抑制） |
| [references/agent-dialogue-orchestration.md](references/agent-dialogue-orchestration.md) | 普通用户对话编排：退出码→话术→授权动作映射、四泳道双结局时序图、隐私与最小打扰原则 |
| [references/real-machine-verification.md](references/real-machine-verification.md) | openKylin 3.0/kylin-wlcom 只读真机验证矩阵、验证中发现并修复的缺陷、未覆盖项 |
| [references/skillhub-e2e-verification.md](references/skillhub-e2e-verification.md) | 本地 Agent+SkillHub 全栈部署、自有技能发布/扫描/CLI 安装/真机运行的端到端验证与踩坑 |

## 与套件其他技能的关系

```
部署/排障（本技能）
   │
   ├─ 开跑前：linux-capture-injection-probe   探测 grim/wtype/ydotool 通道
   ├─ 操作前：linux-session-health-check      会话前台/未锁屏门禁与恢复
   └─ 操作后：linux-ui-visual-verify          截图证据 + 视觉断言回读
```

## 事实来源与边界

- 依据：`github.com/iflytek/astron-agent`、`github.com/iflytek/astron-rpa`
  主分支源码与官方文档（2026-09-28 浅克隆阅读）、SkillHub 技能包协议
  （`gitee.com/i-flytek-op/skillhub`）、grim/wtype/ydotool 官方手册与 KDE
  上游 issue；
- 组件分级为**静态源码证据**，未在 openKylin 真机逐原子动态运行；矩阵文档
  末尾附了真机验证清单，生产/参赛演示前应逐项跑通；
- 上游版本演进可能改变实现，引用前以目标版本源码与官方文档为准。

## 依赖技能

- `linux-capture-injection-probe`、`linux-session-health-check`、
  `linux-ui-visual-verify`

本技能为纯文档技能，无运行时依赖。

## 兼容性

- 文档面向 openKylin 2.0（UKUI Wayland/wlcom 与 X11）；结论中 Wayland 通道
  部分对 wlroots 系发行版通用；服务端部署适用于官方 compose 支持的
  Linux/amd64、arm64 环境，多架构以官方说明为准。
