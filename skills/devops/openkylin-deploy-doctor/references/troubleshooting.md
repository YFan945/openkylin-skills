# openKylin 容器部署排障手册（实战记录 v1.1）

> 本手册记录在一台 openKylin 3.0 (huanghe) x86_64 物理机上，从零部署
> 讯飞 Astron Agent 开源版容器栈时真实踩过的 **11 类坑**。每条都含
> **现象 → 根因 → 检测 → 修复**，可作 `openkylin-deploy-doctor` 技能的
> 详细参考资料。

---

## 环境基线（实测机）

- 系统：openKylin 3.0 (huanghe)，内核 7.0.0-2-generic，UKUI 桌面
- CPU：i5-12400F（6 核 12 线程）；内存：15 GiB（2×8GB DDR4-3200）
- 磁盘：/ 47G 可用，/home 93G 可用
- 网络：GitHub 系不稳、Docker Hub 被墙、`ghcr.io` 直连可用、
  `raw.githubusercontent.com` 不可达

---

## 坑 1：docker 命令找不到（OSTree 分层布局）

**现象**
```
sudo: docker：找不到命令
```
但 `dpkg -l docker.io` 显示 `24.0.7-ok3` 已安装。

**根因**
openKylin 3.0 使用 OSTree / 系统分层布局，dockerd 与 docker CLI
实际位于 `/var/opt/system/bin/`，**不在默认 PATH**：

```
systemctl cat docker | grep ExecStart
# ExecStart=/opt/system/bin/dockerd --config-file=/opt/system/conf/docker/daemon.json
find / -name dockerd 2>/dev/null
# /var/opt/system/bin/dockerd
```

**修复**
```bash
sudo ln -sf /var/opt/system/bin/docker /usr/local/bin/docker
sudo usermod -aG docker "$USER"
# 重新登录终端后生效
```

---

## 坑 2：改 /etc/docker/daemon.json 加速器不生效

**现象**
按网上教程改了 `/etc/docker/daemon.json` 加速器，重启 docker 后
`docker info` 里 registry mirrors 仍是空。

**根因**
dockerd 的 `ExecStart` 带了 `--config-file=/opt/system/conf/docker/daemon.json`，
**配置文件实际以 `--config-file` 指定的为准**，`/etc/docker/daemon.json`
被完全忽略。

**检测**
```
systemctl cat docker 2>/dev/null | grep -o -- '--config-file=[^ ]*'
# --config-file=/opt/system/conf/docker/daemon.json
```

**修复**
把加速器写到真实路径 `/opt/system/conf/docker/daemon.json`：
```json
{
  "registry-mirrors": ["https://docker.m.daocloud.io"]
}
```
然后 `sudo systemctl restart docker`。

> ⚠️ 实测 `docker.m.daocloud.io` 可用；Docker Hub 直连被墙。

---

## 坑 3：镜像源连通性（实测结论）

| 上游 | 状态 |
|------|------|
| Docker Hub (`registry-1.docker.io`) | ❌ 被墙 |
| `docker.m.daocloud.io` | ✅ 可用（加速器） |
| `ghcr.io` | ✅ 直连可用（慢但稳） |
| `raw.githubusercontent.com` | ❌ 不可达（返回 000） |

**raw GitHub 替代源（实测 200）**
- `https://cdn.jsdelivr.net/gh/<user>/<repo>@<branch>/<path>` （推荐，~0.6s）
- `https://ghproxy.net/https://raw.githubusercontent.com/...`

---

## 坑 4：bind mount 源不存在被静默建为空目录

**现象**
```
OCI runtime create failed: error mounting ".../config/knowledge/config.env" ...
not a directory: Are you trying to mount a directory onto a file (or vice-versa)?
```

**根因**
compose 里 `./config/<svc>/config.env` 这类文件在宿主机不存在时，
Docker 的 bind mount **会自动创建一个同名空目录**，目录挂成文件 → 启动失败。

**通用教训**
> Docker/Compose 的 bind mount，宿主机源路径不存在时会自动创建为空目录，
> 报 "not a directory" 一律先怀疑这个。

**检测与修复**
脚本通过 `--project-dir ./astron` 扫描 compose 文件中的 volume 引用，
自动发现空目录（假目录）：
```
test -f ./config/knowledge/config.env && echo OK || echo "缺失，需先下载该文件"
# 若发现是空目录而非缺失文件：
sudo rm -rf ./config/knowledge/config.env   # 删掉 Docker 建的假目录
# 然后下载真实 config.env 到该路径
```

---

## 坑 5：compose 端口冲突（不要盲改）

**现象**
```
Error starting user proxy: listen tcp4 0.0.0.0:8001: bind: address already in use
```

**根因**
compose 硬编码端口（8000/8001/8002 常被占），脚本检测到 8000 被占后
**盲改**成 8001，又冲突。

**修复**
动态扫描空闲端口再写入：
```bash
find_free_port() {
  local p
  for p in "$@"; do
    if ! (exec 3<>/dev/tcp/127.0.0.1/$p) 2>/dev/null; then
      echo "$p"; return
    fi
  done
}
```
然后把可用端口写进 `.env` 的 `CASDOOR_PORT` / `EXPOSE_NGINX_PORT` 等变量。

---

## 坑 6：sudo 下 $HOME 指向 /root

**现象**
`sudo bash install.sh` 里所有 `$HOME/xxx` 路径指到 `/root/xxx`，
文件找不到，脚本"看起来成功实际失败"。

**根因**
sudo 会重置 `$HOME=/root`。

**检测**
```
sudo bash -c 'echo $HOME'   # 输出 /root
```

**修复**
脚本里用真实家目录：
```bash
REAL_HOME=$(getent passwd "${SUDO_USER:-$USER}" | cut -d: -f6)
```

**连带教训**
清理/关键操作**不要**用 `2>/dev/null` 吞 stderr，否则"看起来成功实际失败"。

---

## 坑 7：raw.githubusercontent 不可达

**现象**
`curl` 拉 GitHub raw 文件返回 `000`，git clone 退出码 128。

**修复**
改用 jsDelivr：
```
https://raw.githubusercontent.com/<u>/<r>/<branch>/<path>
        ↓
https://cdn.jsdelivr.net/gh/<u>/<r>@<branch>/<path>
```

---

## 坑 8：中文 locale 导致 grep 匹配失败

**现象**
脚本里 `grep "关键词"` 在中文 locale 下返回空结果，
但肉眼能看到文件里确实有该内容。

**根因**
当 `LANG=C` 或 `LC_CTYPE=POSIX` 时，grep 对多字节字符（如中文）
的处理可能异常。openKylin 默认可能未设置 UTF-8 locale。

**检测**
```
echo $LANG          # 可能是空的或 C
echo "测试中文" | grep -q "中文" && echo OK || echo FAIL
```

**修复**
在脚本开头强制设置：
```bash
export LANG=C.UTF-8
export LC_ALL=C.UTF-8
```

---

## 坑 9：用户不在 docker 组

**现象**
每次运行 `docker` 命令都需要 `sudo`，否则报 `permission denied`。

**根因**
安装 docker 时未将当前用户加入 `docker` 组。

**检测**
```
groups $USER     # 输出中应包含 docker
getent group docker  # 组是否存在
```

**修复**
```bash
sudo usermod -aG docker "$USER"
# 必须重新登录终端（或 newgrp docker）才生效
```

---

## 坑 10：磁盘空间不足

**现象**
容器镜像拉取中途失败（`no space left on device`），
或数据卷写入时报错。

**根因**
openKylin 默认分区 `/` 只有约 47GB（OSTree 分层本身占用较大），
17 个 Astron 容器镜像 + 数据卷可能吃掉 10–15GB。

**检测**
```
df -h / /home
# 关注 Avail 列是否 > 10GB
```

**修复**
```bash
# 定位大文件/目录
du -h / --max-depth=1 | sort -rh | head -20
# 清理选项：
#   docker system prune -a      # 清理无用镜像和容器
#   docker volume prune          # 清理未使用的数据卷
#   journalctl --vacuum-size=200M  # 缩小系统日志
```

---

## 内存实测（Astron Agent 17 容器）

| 容器 | 内存 (MiB) |
|------|-----------|
| core-workflow | 2586.6 |
| console-hub | 1036.3 |
| nginx | 337.4 |
| mysql | 524.0 |
| core-aitools | 264.7 |
| 其余 core-* | 130–210 各 |
| **合计** | **≈ 6591 MiB (6.44 GiB)** |

非容器基线约 3.4 GiB → 总计约 9.8 / 15.4 GiB，余量约 5.6 GiB。
（注：这是单栈 Astron；叠加 SkillHub + RPA 需按需启停，不必常驻。）
