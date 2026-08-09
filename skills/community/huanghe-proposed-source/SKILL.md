---
name: "huanghe-proposed-source"
description: "Add or remove the huanghe-proposed stanza in /etc/apt/sources.list.d/openkylin.sources"
---

# huanghe-proposed-source

管理 openKylin 的 `huanghe-proposed` 软件源配置（添加 / 删除 / 查询状态）。

## 背景

- 目标文件：`/etc/apt/sources.list.d/openkylin.sources`（deb822 格式，段落间以空行分隔）
- 出厂自带：`huanghe`、`huanghe-security`、`huanghe-update` 三段
- 本技能管理的是用户自定义的第四段：`Suites: huanghe-proposed`（**非出厂配置**）
- `huanghe-proposed` 是 openKylin 的候选更新源（proposed），一般用于提前验证待发布的更新包

## 何时使用（唤醒词）

以下任一表述都意味着用户想要启用/禁用这个源：

- 「抢先体验」「尝鲜」「体验最新版本」「试用最新版」
- 「proposed 源」「开发分支仓库」「测试源」「内测源」「候选更新源」
- 「加/删 huanghe-proposed」等直接指令

注意：**添加前必须先向用户说明风险并征得确认**（见「风险提示」），不能直接执行。

本技能只增删 `huanghe-proposed` 段落，**绝不改动其他段落**。

## 风险提示（必须告知用户）

`huanghe-proposed` 是 **openKylin 的开发分支仓库**，面向有兴趣抢先体验最新版本的用户，
但存在明显风险：

- 包含**未经充分测试**的最新版本包，可能不稳定、有兼容性问题
- 部分包可能破坏现有功能或依赖（如 AI 组件、桌面组件）
- **升级前请记得备份重要数据/系统**（源配置文件的自动备份只能保证源配置可回滚，
  不能保护已安装的软件包）
- 不建议在主力机/生产环境长期开启；建议在需要尝鲜时临时添加，用完后移除
- 遇问题可执行 `remove` 移除该源，或恢复最新备份 `/var/backups/openkylin.sources.bak-<时间戳>`

## 执行流程

1. 先查当前状态（无需提权）：

   ```
   python3 scripts/manage_huanghe_proposed.py status
   ```

2. 添加（**先说明风险并确认，再执行**；自动弹 polkit 授权框，无需手动 sudo）：

   ```
   python3 scripts/manage_huanghe_proposed.py add
   ```

   执行前先向用户复述：这是开发分支仓库，包含未充分测试的最新版本包，存在不稳定风险，
   **并提醒升级前记得备份重要数据**，然后询问是否确认添加。用户同意后，脚本会通过
   `pkexec` 重新以 root 运行，桌面弹出授权对话框（kare / ukui polkit 代理），输入密码
   后继续。授权成功后如需刷新索引，可加 `--update` 参数自动执行 `apt-get update`；
   否则安装前手动 `sudo apt-get update`。注意：`apt-get update` 失败（如某个镜像源
   404）不影响源配置本身的添加，脚本会给出警告并继续，可稍后重试。

3. 删除（同样自动弹授权框）：

   ```
   python3 scripts/manage_huanghe_proposed.py remove
   ```

4. 验证：再次执行 `status` 确认结果；如需回滚，恢复最新的备份
   `/var/backups/openkylin.sources.bak-<时间戳>`。

## 提权说明（pkexec）

- 桌面图形会话（X11/Wayland）下，add/remove 会自动弹授权框，无需预先输入 sudo
- 无图形会话（如纯 SSH）时 pkexec 会失败，脚本会打印等价的 sudo 命令供手动执行
- 用户取消授权框时脚本不修改任何文件，安全退出
- 提权后的命令若因其他原因失败（如 apt-get update 报错），脚本会显示实际退出码，
  不会误报为提权失败

## 安全性

- **配置文件自动备份**：每次修改前备份到 `/var/backups/`（`openkylin.sources.bak-<时间戳>`），
  不在 `/etc/apt/sources.list.d/` 下留任何备份文件（仅保证源配置可回滚，不代表数据备份）
- **幂等**：已存在时 add、不存在时 remove 均为无操作，可放心重复执行
- **不误伤**：仅按 `Suites: huanghe-proposed` 精确匹配段落，其余内容字节级保留
- **原子写入且保留权限**：临时文件 + rename，并保留原文件的权限位（不因写入变成 0600）
- **测试/演练**：把文件复制到 /tmp 后用 `--file` 指定即可，无需提权

## 示例

```bash
# 查看状态（无需提权）
python3 scripts/manage_huanghe_proposed.py status
# → huanghe-proposed: present in ... (stanza #4) ...

# 添加并刷新索引（自动弹授权框）
python3 scripts/manage_huanghe_proposed.py add --update

# 删除（自动弹授权框）
python3 scripts/manage_huanghe_proposed.py remove
```

## 附注

- openKylin Huanghe 使用 deb822（.sources）格式，老式 sources.list 单行格式不适用
- 该源的 URI 与出厂源一致（archive.build.openkylin.top），仅 Suites 不同
- remove 之后文件与出厂三段配置字节级一致，可放心恢复出厂状态
- 写入配置文件的注释为中性描述（`# huanghe-proposed source (not factory default)`），
  不包含任何工具品牌字样
