---
name: openkylin-deploy-doctor
version: 1.1.1
license: MulanPSL-2.0
description: >-
  openKylin（含银河麒麟等 OSTree / 系统分层布局）上容器化部署的"体检医生"。
  自动诊断 Docker 容器栈部署时最高发的 11 类坑位：docker CLI 不在 PATH、
  dockerd 实际路径非标准、--config-file 使 daemon.json 失效、镜像源连通性、
  compose 端口冲突、sudo 下 $HOME 指向 /root、raw.githubusercontent 不可达、
  bind mount 假目录、中文 locale 致 grep 失败、docker 组权限、磁盘空间。
  输出结构化 JSON 报告 + 彩色文本报告 + 可一键生成的修复脚本。
metadata:
  {
    "openclaw": {
      "os": ["linux"],
      "requires": { "bins": ["docker", "systemctl", "curl", "python3", "bash"] }
    }
  }
---

# openKylin 部署体检医生（openkylin-deploy-doctor）v1.1.1

一键诊断 openKylin 系列发行版在部署 Docker / 容器编排栈（如 Astron Agent、SkillHub、
各类 docker-compose 项目）时最容易踩的 **11 类坑**，并给出可复制的修复命令或
一键生成修复脚本。

## 使用场景

- 在 openKylin / 银河麒麟上装好 Docker 后，`docker` 命令找不到
- 改了 `/etc/docker/daemon.json` 加速器却不生效
- `docker pull` 部分镜像拉不动（Docker Hub 被墙、ghcr 慢、raw GitHub 不可达）
- `docker compose up` 报 `not a directory` / `bind: address already in use`
- 用 `sudo bash script.sh` 跑安装脚本，路径全指错
- 中文 locale 下 grep/sed 匹配失败
- 想给一台新 openKylin 机器做一次部署前"全身体检"

## 快速开始

```
python3 scripts/main.py                    # 全身体检（彩色文本报告）
python3 scripts/main.py --json report.json # JSON 报告落盘
python3 scripts/main.py --generate-fix fix.sh  # 生成修复脚本（不执行）
python3 scripts/main.py --check accelerator    # 只测镜像源连通性
python3 scripts/main.py --check ports          # 只测端口冲突
python3 scripts/main.py --project-dir ./astron # 指定 compose 项目目录
```

## 十一大坑位速查

### 1. docker CLI 不在 PATH（OSTree 分层布局）

**现象**：`sudo docker` 报 `找不到命令`，但 `dpkg -l docker.io` 显示已安装。
**根因**：openKylin 3.0 用 OSTree 布局，docker CLI 在 `/var/opt/system/bin/`，不在默认 PATH。
**修复**：
```bash
sudo ln -sf /var/opt/system/bin/docker /usr/local/bin/docker
sudo usermod -aG docker "$USER"
```

### 2. dockerd 实际路径非标准

**现象**：`find / -name dockerd` 找到 `/var/opt/system/bin/dockerd` 而非 `/usr/bin/dockerd`。
**根因**：OSTree 分层布局将系统二进制放在 `/var/opt/system/bin/`。
**检测**：自动扫描候选路径，非标准路径标记 WARN。

### 3. --config-file 使 /etc/docker/daemon.json 失效

**现象**：改了 `/etc/docker/daemon.json` 加速器，重启后不生效。
**根因**：dockerd 的 `ExecStart` 带 `--config-file=/opt/system/conf/docker/daemon.json`，
**以该文件为准**，`/etc/docker/daemon.json` 被完全忽略。
**检测**：`systemctl cat docker | grep --config-file`
**修复**：把配置写到 `--config-file` 指定的真实路径。

### 4. 镜像源 / 上游连通性

**实测结论**：Docker Hub 被墙；`docker.m.daocloud.io` 可用；
`ghcr.io` 直连可用但慢；`raw.githubusercontent.com` 不可达。
**替代源**：`cdn.jsdelivr.net/gh/<user>/<repo>@<branch>/<path>`

### 5. bind mount 源缺失被静默建为空目录

**现象**：`OCI runtime create failed: ... not a directory`
**根因**：compose 里引用的文件在宿主机不存在时，Docker **自动创建同名空目录**。
**检测**：需指定 `--project-dir`，脚本扫描 compose 文件中的 volume 引用并检查是否存在假目录。
**修复**：删除假目录 → 下载真实文件到该路径。

### 6. compose 端口冲突

**现象**：`listen tcp4 0.0.0.0:PORT: bind: address already in use`
**修复**：动态扫描空闲端口再写入 `.env`，不要盲改硬编码值。

### 7. sudo 下 $HOME 指向 /root

**现象**：`sudo bash script.sh` 里 `$HOME/xxx` 全指向 `/root/xxx`。
**修复**：
```bash
REAL_HOME=$(getent passwd "${SUDO_USER:-$USER}" | cut -d: -f6)
```

### 8. raw.githubusercontent 不可达

**现象**：`curl` 拉 GitHub raw 文件返回 `000`。
**修复**：走 jsDelivr 替代源。

### 9. 中文 locale 导致 grep/sed 匹配失败

**现象**：locale 为 `C` 或 `POSIX` 时，中文 grep 匹配返回空。
**修复**：`export LANG=C.UTF-8; export LC_ALL=C.UTF-8`

### 10. 用户不在 docker 组

**现象**：每次 `docker` 命令都需要 `sudo`。
**修复**：`sudo usermod -aG docker "$USER"` 并重新登录终端。

### 11. 磁盘空间不足

**现象**：容器镜像拉取或数据卷写入时空间不足。
**检测**：检查 `/` 和 `/home` 可用空间是否 > 10GB（可配置）。
**修复**：`du -h / --max-depth=1 | sort -rh | head` 定位大文件清理。

## 输出模式

| 模式 | 用法 | 说明 |
|------|------|------|
| 文本报告 | `python3 main.py` 或 `--text` | 彩色终端输出，PASS/WARN/FAIL/SKIP 标签 |
| JSON 报告 | `--json FILE` | 结构化 JSON，方便其他工具消费 |
| 单项检查 | `--check <name>` | 只跑指定的检查项 |
| 修复脚本 | `--generate-fix FILE.sh` | 根据 warn/fail 项生成可执行修复脚本 |

## 依赖

- `docker` / `docker compose`（v2 插件）
- `systemctl`（读取 docker 服务定义）
- `curl`（连通性探测）
- `python3 >= 3.8`（运行诊断脚本，仅标准库）

## 注意事项

1. 本技能默认**只读诊断**，不自动执行破坏性操作。`--generate-fix` 生成的脚本也需用户确认后才执行。
2. 修改 `daemon.json` / 重启 docker 需 sudo，请在真实 openKylin 机器上操作。
3. 镜像源连通性随网络环境变化，报告以"当前实测"为准。
4. openKylin 不同版本路径可能不同，脚本以探测结果为准，不硬编码假设。
5. 完整排障记录见 `references/troubleshooting.md`。
6. 版本历史：v1.0.0（7 项基础检查）→ v1.1.0（+4 项增强检查 + 文本报告 + 修复脚本生成）→ v1.1.1（修复镜像源连通性在不可达时被误判为可达的 bug）
