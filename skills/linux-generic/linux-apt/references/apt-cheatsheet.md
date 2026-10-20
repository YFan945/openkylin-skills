# apt 速查与 openKylin 说明

## 命令对照

| 目的 | 原生命令 | 本技能 |
|------|----------|--------|
| 刷新索引 | `sudo apt update` | `update` |
| 搜索 | `apt-cache search <kw>` | `search <kw>` |
| 详情 | `apt-cache policy/show <pkg>` | `show <pkg>` |
| 可升级 | `apt list --upgradable` | `list-upgradable` |
| 模拟 | `apt-get -s install <pkg>` | `simulate install <pkg>` |
| 安装 | `sudo apt install <pkg>` | `install <pkg>`（先计划后确认） |
| 卸载 | `sudo apt remove/purge <pkg>` | `remove <pkg> [--purge]` |
| 升级 | `sudo apt upgrade` / `full-upgrade` | `upgrade [--full]` |
| 清理依赖 | `sudo apt autoremove` | `autoremove` |
| 清理缓存 | `sudo apt clean` | `clean` |
| 修复中断 | `sudo dpkg --configure -a` | 巡检提示，确认后手动执行 |
| 修复依赖 | `sudo apt-get -f install` | `simulate fix` 先看方案 |
| 锁定版本 | `sudo apt-mark hold <pkg>` | 巡检中展示 hold 列表 |

## 脚本为什么用 apt-get 而不是 apt

`apt` 的输出格式面向人类且“不保证稳定”（会打印 `WARNING: apt does not have a stable CLI interface`），脚本解析使用 `apt-get` / `apt-cache`，并强制 `LC_ALL=C` 保证输出可解析；`apt list --upgradable` 仅用于读取可升级列表。

## openKylin 软件源

- 源配置位于 `/etc/apt/sources.list` 与 `/etc/apt/sources.list.d/`。
- 官方源地址、系列代号（如 `nile`）和组件以 openKylin 官方文档为准；巡检会统计含 `openkylin` 字样的源条数，并提示第三方源。
- 软件商店与系统更新在后台运行时会持有 dpkg 锁。

## 模拟输出解析规则（apt-get -s）

```
Inst <pkg> [<旧版本>] (<新版本> <源> [<架构>])   # 有 [旧版本] = 升级，否则 = 新安装
Remv <pkg> [<旧版本>]                            # 删除
N upgraded, N newly installed, N to remove and N not upgraded.
```
