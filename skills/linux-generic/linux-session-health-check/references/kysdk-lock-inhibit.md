# 主动预防：openKylin KYSDK 禁止锁屏接口（可选）

会话门禁解决的是"已经锁屏/失活后怎么办"。在 openKylin 上还有**官方的主动
预防手段**：无人值守任务运行期间通过 KYSDK 电源管理接口禁止自动锁屏与息屏，
任务结束后释放。属于 openKylin 专有扩展，不具备跨发行版可移植性。

## 官方依据

openKylin《openKylin SDK 开发指南》（系统能力 SDK，KYSDK V3.0）"锁屏设置"
小节（接口自 KYSDK 1.2.0 起提供）：

| 项 | 内容 |
|----|------|
| 头文件 | `libkylockscreen.h` |
| 动态库 | `/usr/lib/<arch-tuple>/libpowermanager.so`（如 `x86_64-linux-gnu`） |
| pkg-config | `kysdk-powermanagement` |
| 接口 | `uint32_t kdk_set_inhibit_lockscreen(const char *appName, const char *reason)` |
| 返回 | `>0` 成功，返回 inhibit flag；`0` 失败 |
| 释放 | `int kdk_un_inhibit_lockscreen(uint32_t flag)`，返回 `0` 成功、`-1` 失败 |

同模块另有电源活动相关只读接口（自 2.4.1.0 起）：
`kdk_power_get_screenidle_timeout()`（息屏超时秒数）、
`kdk_power_is_active()`（0=活动）等，可用于任务前诊断当前电源策略。

## 最小用法（C++，编译期依赖 KYSDK 开发包）

```cpp
#include <cstdint>
#include <cstdio>
#include "libkylockscreen.h"

int main(int argc, char** argv) {
    // 任务开始：申请禁止锁屏。appName/reason 会出现在系统的抑制者列表中
    uint32_t flag = kdk_set_inhibit_lockscreen(
        "unattended-rpa", "automated UI test run in progress");
    if (flag == 0) {
        std::perror("inhibit failed");
        return 1;
    }
    // ... 此处运行无人值守任务 ...
    // 任务结束（务必释放，含异常退出路径）：
    if (kdk_un_inhibit_lockscreen(flag) != 0) {
        std::perror("uninhibit failed");
        return 2;
    }
    return 0;
}
```

构建（以官方指南给出的 pkg-config 名称为准）：

```bash
g++ inhibit_guard.cpp -o inhibit_guard \
  $(pkg-config --cflags --libs kysdk-powermanagement)
```

## 使用边界

- **生命周期必须成对**：拿到 flag 后必须保证任务退出（含崩溃/被杀的兜底，
  例如外层 watchdog 或 systemd `ExecStopPost`）时调用 uninhibit，否则系统
  将长期不锁屏；
- 只抑制"自动锁屏/息屏"，不替代会话门禁：VT 切换、手动锁屏、会话被终止等
  情况仍需 `linux-session-health-check` 兜底；
- 与其他电源抑制者（播放器、演示模式等）共存，按 appName/reason 区分；
- 该接口为 openKylin KYSDK 专有；通用发行版上的等价手段是桌面各自的
  idle-inhibit（Wayland `idle-inhibit-unstable-v1`，需合成器与客户端支持）
  或 `systemd-inhibit --what=idle`（仅抑制 systemd 级 idle，不保证覆盖
  桌面锁屏程序）；
- KYSDK 版本、接口可用性以目标系统上的头文件/库与官方指南为准；在不具备
  KYSDK 的系统上跳过本手段，门禁脚本本身不依赖它。

## 与套件的关系

本套件脚本保持零第三方依赖、不链接 KYSDK；是否使用本接口由使用方在其
runner/守护层决定。推荐组合：任务开始申请 inhibit → 每轮关键操作前仍跑
会话门禁（grim 判读）→ 任务结束释放 inhibit。
