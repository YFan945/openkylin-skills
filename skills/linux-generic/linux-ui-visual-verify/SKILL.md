---
name: linux-ui-visual-verify
description: 无人值守桌面 RPA（含 AstronRPA）操作后的屏幕回读验证。按用例把屏幕画面（Wayland 用 grim、X11 用 xwd）截图留证为带时间戳的证据包，生成给多模态 Agent 的 yes/no/uncertain 断言问题，记录判读结论并汇总报告；也可用 AstronRPA 的 CV.is_image_exist 做无大模型的模板断言。当需要确认点击/输入是否真的生效、操作后窗口或提示是否出现、给 RPA 流程加视觉断言、留存自动化执行证据、做 before/after 画面对比时使用。
metadata:
  openclaw:
    os: ["linux"]
    requires:
      bins: ["python3"]
x-astron-category: devops
x-astron-runtime: linux
---

# Linux 桌面操作视觉回读验证

## 技能描述

桌面 RPA 的返回码只表示"调用完成"，不表示"操作生效"——Wayland 下焦点变化、
合成器动画、弹窗拦截、会话失活都可能让一次看似成功的点击/输入没有任何界面
结果。本技能用 **capture → prepare → Agent 判读 → record → report** 的证据化
闭环，把"操作是否生效"变成可留痕、可复查的断言：

1. `capture`：按当前会话通道截图（Wayland grim / X11 xwd+convert），写入
   `证据根目录/<用例>/<时间戳>/shot.png` 与 `manifest.json`；
2. `prepare`：生成断言包 `assertion.json`（截图绝对路径、问题、yes/no/uncertain
   选项、期望），交给多模态 Agent；
3. Agent 读图回答，`record` 把结论与备注写回清单；
4. `report` 汇总全部用例的通过/失败/待定统计（存在 no 时退出码 1）。

脚本只负责取证与留痕，**画面判读由多模态 Agent 完成**；无大模型时可用
AstronRPA 原生 `CV.is_image_exist` 原子做模板断言（见 references）。零第三方
依赖；模块入口 `main(**kwargs)` 可被 `Script.module` 原子直接调用。

## 使用场景

- AstronRPA/无人值守流程关键步骤后的生效确认（"窗口是否打开/勾选是否生效/
  错误提示是否出现"）
- before/after 画面对比（操作前一张、操作后一张）
- CI 真机测试的失败现场留证（截图 + 结构化清单，直接挂到测试报告）
- 不便于走控件树（AT-SPI 不可用、自绘界面）时的最后一道验证

## 前置条件

- `python3`（标准库）；
- 截图通道：Wayland `grim`；X11 `xwd`+ImageMagick `convert`；用
  `linux-capture-injection-probe` 先确认；
- 运行在目标图形会话环境中（`XDG_SESSION_TYPE`/`WAYLAND_DISPLAY`/`DISPLAY`）；
- 判读方：多模态 Agent（默认），或 AstronRPA `CV.*` 模板匹配（自带 OpenCV）。

## 执行流程

### 1. 操作前/后截图取证

```bash
# 操作前
python3 scripts/visual_verify.py capture --root ./evidence \
  --case network-enable --tag before --question "网络开关当前是否为关闭?"

# ... 执行业务 RPA 操作 ...

# 操作后
python3 scripts/visual_verify.py capture --root ./evidence \
  --case network-enable --tag after --question "网络开关是否已变为开启且已连接?"
```

产物：`./evidence/network-enable/<时间戳>/{shot.png,manifest.json}`，并用
`latest.json` 指向最新快照。区域截图：`--region X,Y,W,H`（grim 传 `-g`，
X11 用 ImageMagick `-crop`）。

### 2. 生成断言并由 Agent 判读

```bash
python3 scripts/visual_verify.py prepare --root ./evidence \
  --case network-enable --question "网络开关是否已变为开启且已连接?" --expect yes
```

输出 `assertion.json`：

```json
{
  "shot": "/abs/path/evidence/network-enable/2026.../shot.png",
  "question": "网络开关是否已变为开启且已连接?",
  "answer_choices": ["yes", "no", "uncertain"],
  "expect": "yes",
  "instruction": "请查看截图并只回答 yes/no/uncertain ..."
}
```

Agent 打开 `shot` 图片，严格按 yes/no/uncertain 回答；问题应描述**可从画面
直接判定的单一事实**，不要问原因或意图（断言提问规范见 references）。

### 3. 记录结论

```bash
python3 scripts/visual_verify.py record --root ./evidence \
  --case network-enable --verdict yes --note "开关高亮，SSID 已显示已连接"
# 失败：
python3 scripts/visual_verify.py record --root ./evidence \
  --case network-enable --verdict no --note "仍为关闭态，疑似点击落在通知栏外"
```

### 4. 汇总报告

```bash
python3 scripts/visual_verify.py report --root ./evidence
# summary: {"yes": n, "no": n, "uncertain": n, "pending": n, "total": n}
# 退出码：存在 no → 1；否则 0
```

### 5. AstronRPA 编排形态

- `System.run_command` 顺序调用 capture / record，或 `Script.module` 直接调用：

  ```python
  from visual_verify import main
  main(action="capture", case="network-enable", tag="after",
       question="网络开关是否已变为开启且已连接?")
  # 多模态节点读图后：
  main(action="record", case="network-enable", verdict="yes")
  ```

- 无大模型旁路：用 `CV.is_image_exist` 在截图/当前画面上匹配预期控件模板，
  再以 `record --verdict yes/no` 落账；判据组织与误判规避见
  `references/assertion-workflow.md`。

## 输出产物

1. 证据目录：每用例每时间戳一份 `shot.png` + `manifest.json` + 可选
   `assertion.json`；
2. `latest.json`：用例最新快照指针；
3. `report` JSON：yes/no/uncertain/pending/total 与明细列表；
4. 退出码：操作成功 0；参数/环境错误 4；report 中存在断言 no → 1。

## 边界与注意事项

1. 脚本不做图像内容判断，只取证与留痕；判读责任在调用方，避免把模糊画面
   强行归为 yes/no——`uncertain` 是正式结果，应触发补拍或人工，而不是重试
   业务操作；
2. 截图失败显式报错（通道不通/非图形会话），不生成空证据；
3. 证据可能含用户名、主机名、窗口内容、通知：证据目录默认本地留存
   （`evidence/` 已在 .gitignore 语义中，不应入库）；对外分享前裁剪；
4. 区域坐标受分辨率/缩放率影响，跨分辨率复用需重新取区域；
5. 动画过渡会造成瞬时中间态：操作后建议短暂等待或对同一用例连续 capture
   2–3 次，以稳定帧断言；
6. 断言问题保持单一、可观察、二值化；一次只验证一个事实；
7. Wayland 锁屏期/会话失活时 grim 可能失败——关键操作前先过
   `linux-session-health-check` 门禁。

## 依赖技能

- `linux-capture-injection-probe`：确认截图通道
- `linux-session-health-check`：操作前会话门禁
- `astron-rpa-linux-runbook`：`CV.*` 等原子在 Linux 的能力边界

## 参考资料

- [断言提问与 CV 旁路工作流](references/assertion-workflow.md)

## 兼容性

- 已在 **openKylin 3.0（huanghe）x86_64 / UKUI Wayland（kylin-wlcom）** 只读真机验证 grim 截图的 capture→report 全链路（2026-09-28，记录见 runbook 技能 `references/real-machine-verification.md`）；
- openKylin 2.0（x86_64；wlcom(Wayland)/X11 结论一致，待真机回归；ARM64/RISC-V/LoongArch
  同等待回归）；其他带 grim 或 xwd 的 Linux 桌面
