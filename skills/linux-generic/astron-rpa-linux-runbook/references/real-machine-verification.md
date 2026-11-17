# 真机验证记录（只读）

本文件记录本套件在真实 openKylin UKUI Wayland 机器上的只读验证结果。验证只
使用 loginctl/grim 等只读查询与临时目录截图（截图校验尺寸后即删，不查看、
不留存画面内容），未做任何注入、锁屏、激活、装包或系统配置变更。

- 验证日期：2026-09-28
- 机器画像（去标识）：openKylin **3.0 (huanghe)** x86_64，内核 7.0.0-2-generic，
  UKUI Wayland 登录会话（`Type=wayland`、`Class=user`、绑定 `seat0`、VT8），
  systemd 259（openKylin 定制版），Python 3.12.2，Pillow 12.1.1
- 合成器进程（`/proc/<pid>/comm` 实测）：`kylin-wlcom`（启动参数
  `kylin-wlcom -s ukui-session`），另有 `kylin-wlcom-wra…`（wrapper，被截断
  到 15 字符）与 rootless `Xwayland`（监听 `:1`）

## 验证矩阵与结果

| # | 验证项 | 命令/入口 | 结果 |
|---|---------|-----------|------|
| 1 | SSH(tty) 会话不误判为图形会话 | `probe_channels.py --json`（无图形环境变量） | exit 4，告警"未识别图形会话"，不给出推荐 ✓ |
| 2 | 图形会话环境下静态探测 | 导出 `XDG_RUNTIME_DIR=/run/user/1000`、`WAYLAND_DISPLAY=wayland-0`、`XDG_SESSION_TYPE=wayland` 后运行 | exit 0；识别合成器 `kylin-wlcom`（wlroots 系）；推荐 capture=grim、injection=ydotool ✓ |
| 3 | grim 协议实测 | `--probe-live` | `grim_capture.ok=true`；实抓 PNG 1280×1024、约 870 KB，签名与尺寸合法，随后删除 ✓ |
| 4 | 会话门禁自动发现 | `session_guard.py --json`（SSH 内，不显式指定会话） | 枚举到唯一 seat 图形会话，输出 `NEEDS_VISUAL`/4，`Active=yes`、`LockedHint=no`，截图落盘供判读 ✓ |
| 5 | 视觉回读链路 | `visual_verify.py capture/prepare/record/report` | 四步 exit 0，report 汇总 yes=1/no=0，manifest 字段完整 ✓ |
| 6 | scrot 在纯 Wayland 必失败（engine 现状的实证） | `scrot x.png` | exit 1，stderr：`scrot: Can't open X display. It *is* running, yeah? [NULL]`，无文件产生 ✓（与静态结论一致） |
| 7 | xdotool 的边界 | `DISPLAY=:0 xdotool getdisplaygeometry` / `DISPLAY=:1 …` | `:0` 报 `Can't open display`；`:1`（Xwayland）返回 `1280 1024`。结论：xdotool 只能经 Xwayland 操作 X11 窗口，不能驱动 Wayland 原生界面 ✓ |
| 8 | uinput/ydotool 就绪度 | 静态探测 | `/dev/uinput` 存在且当前用户可写；`ydotoold` 在运行，socket 为 `$XDG_RUNTIME_DIR/.ydotool_socket`；探测报告据此给出"daemon 与权限就绪" ✓ |
| 9 | ScreenCast portal | gdbus 只读查询 `org.freedesktop.portal.ScreenCast` 版本 | 该系统未提供该 portal（精简安装）；不影响 grim 主通道 ✓ |
| 10 | dHash 旁路输入保护 | 只有 unlocked 基线时运行 `lockscreen_match.py` | 返回 `UNKNOWN`/4："基线不完整（需 locked_*.png 与 unlocked_*.png 各至少一张）"，拒绝单侧基线判定 ✓ |

## 验证中发现并已修复的脚本缺陷

1. **合成器进程名**：文档常写 `wlcom`，真机 comm 实际是 `kylin-wlcom`
   （另有被截断的 wrapper 名 `kylin-wlcom-wra`）。初版探测表只匹配 `wlcom`，
   真机上识别为"undetected"；已补充精确名与 15 字符截断前缀规则，wrapper
   不计为合成器。
2. **loginctl 参数写法**：初版脚本把属性参数拼成 `-p=Id` 单个 argv，
   getopt 会把 `=Id` 当成属性名而**静默返回空**，导致 SSH 下枚举不到图形
   会话；已改为 `"-p","Id"` 两个 argv 元素（官方 man 的短选项用法），修复后
   自动发现恢复正常。

## 尚未验证的项（使用前请在目标机补齐）

- **真实输入注入未执行**：为避免影响同机其他任务，未实际发送 ydotool/wtype
  事件；通道就绪度（uinput 可写、daemon socket 存在）已确认，端到端注入需
  在专用机器上验；
- **锁屏画面的 grim 行为**：未主动触发锁屏；锁屏期 grim 是否被拒、是否能
  抓到锁屏画面，需在专用机采集 locked 基线时确认；
- **失活恢复**：未执行 `loginctl activate`（会话始终 Active）；
- **dHash 全链路**：缺少锁屏基线（不能为测试锁屏），完整判定需在专用机用
  `capture-baseline.sh` 采集 locked/unlocked 双基线后跑；
- **AstronRPA engine 内调用**：该机器未部署 AstronRPA，`Script.module`
  调用本套件脚本的端到端链路未验；
- openKylin **2.0**（wlcom 早期版本）与 ARM64/LoongArch/RISC-V 未验；
  本次验证对象为 openKylin 3.0。

## 回归复检（2026-10-04，修复版代码 f46c47f / eae8760）

针对 6 处缺陷修复（A1/A2/D1/D2/D4/E3）中**可在真机复检的部分**（A1/D1/D2/D4）
在 openKylin 3.0 真机复核；A2（文档模板 fail-closed）与 E3（config 版本号）
为静态修改，已由单测/配置解析覆盖，无真机可运行项。本次复检全程只读
（loginctl 查询、临时目录截图即删、Python 构造调用），未做注入、锁屏、
激活、装包或系统配置变更：

| 项 | 结果 | 证据 |
|---|------|------|
| A1 判不准不再误报锁屏 | 通过 | tty 会话跑 `session-health-check.sh`：`exit=4`、`verdict=UNKNOWN`（修复前误报 LOCKED/exit=1） |
| D2 dhash 模式清理（**仅清理路径**） | 通过 | 截图失败(UNKNOWN)路径下 finally 生效，跑前/跑后 `shc-evidence-*` 残留均为 0 |
| D4 非 wlroots 警告可达 | 通过 | 构造 KWin 场景警告触发（修复前不触发）；kylin-wlcom / sway 不触发；grim 未装不触发 |
| D1 `--recover` 等待语义 | **未触发** | 真机所有会话 Active=yes，不进入 activate 循环（0.04s 返回）；单测覆盖逻辑，等待语义待失活会话 |

**未变化**：dHash 全链路完整判定仍需 locked/unlocked 双基线（「尚未验证」第 4 项）；
失活恢复仍需失活会话（第 3 项）。本表不改变这两项的状态。

> C6（AI SDK 遮蔽 gateway）属 `ai-rag-build`，记录见该技能处，不在本套件范围。

