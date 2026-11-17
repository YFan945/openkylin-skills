# 部署与复现

## 已验证环境

openKylin 3.0 x86_64 桌面虚拟机，4 核、8 GiB 内存、9.2 GiB 交换空间。两套平台同时运行会使用交换空间。Docker 24.0.7，Compose 2.40.3，原生执行环境 Python 3.13.15。

平台使用官方镜像的 `latest` 标签；实际镜像摘要见 [部署记录](deployment-evidence.json)，不能仅凭标签判断后续下载版本相同。源码基线：

| 项目 | 提交号 |
| --- | --- |
| [Astron Agent](https://github.com/iflytek/astron-agent) | `b4f8ed57460cbfb32016a4afd3fd7212987d33c3` |
| [Skillhub](https://github.com/iflytek/skillhub) | `735259728f19a4904c7d8f634da2e467e7771e3c` |
| [AstronRPA](https://github.com/iflytek/astron-rpa) | `3bb676a992c1c0fb0c08b80d7e29881003df2ff8` |

源码提交号标识部署文件和接口参考，不代表 `latest` 镜像一定由该提交构建。

## 1. 本地平台

使用 Astron Agent 的 `docker/astronAgent/docker-compose-with-auth.yaml` 和 Skillhub 的 `compose.release.yml`。分别复制官方环境示例为 `.env`，在本机生成数据库、存储及平台密码，设置文件权限为 `600`。

| 服务 | 本次端口 |
| --- | --- |
| Astron Agent 网页 | 18000 |
| Casdoor 登录 | 18001 |
| Skillhub 网页 | 18080 |
| Skillhub API | 127.0.0.1:18081 |
| 巡检服务 | 18765 |

地址填写 openKylin 虚拟机地址。openKylin 3.0 的 Docker 位于 `/opt/system/bin/docker`，终端找不到命令时先执行 `export PATH="/opt/system/bin:$PATH"`。在各自部署目录启动：

```bash
sudo docker compose -f docker-compose-with-auth.yaml up -d
# 以下命令在 Skillhub 部署目录执行
sudo docker compose -f compose.release.yml up -d
```

本次旧 MinIO 镜像无法下载，使用官方 `RELEASE.2025-07-23T15-54-02Z` 二进制构建本地镜像，见 [兼容配置](minio.md)。Skillhub 数据库与 Redis 使用其官方发布镜像源，地址见部署记录。平台和基础设施不打包进技能。

## 2. 原生执行环境

准备 Python 3.13，在上述固定提交的 AstronRPA 源码根目录安装：

```bash
python3.13 -m venv .venv
.venv/bin/python -m pip install ./engine/shared/astronverse-baseline ./engine/shared/astronverse-actionlib
.venv/bin/python -m pip install --no-deps ./engine/servers/astronverse-executor
```

也可使用 `uv venv --python 3.13 .venv`，再以 `uv pip install --python .venv/bin/python` 安装相同组件。

实际版本：executor 1.0.2、actionlib 1.0.1、baseline 1.0.1。这里只加载原生 `CustomBdb` 及 `atomicMg`，`--no-deps` 跳过当前流程不使用的桌面和浏览器组件。完整 RPA 桌面客户端和 RPA 服务器集群不在此部署范围内。

在技能目录执行：

```bash
export RPA_PYTHON=/你的路径/astron-rpa/.venv/bin/python
"$RPA_PYTHON" scripts/run_native.py --output "$HOME/openkylin-health-reports"
"$RPA_PYTHON" -m unittest discover -s scripts -p test_health.py -v
```

## 3. 启动本机服务

在技能目录执行，绑定地址填写虚拟机 IP。服务只向本机和 Agent 容器提供访问。

```bash
mkdir -p "$HOME/.config/openkylin-health"
chmod 700 "$HOME/.config/openkylin-health"
umask 077
python3 -c 'import secrets; print(secrets.token_urlsafe(48))' > "$HOME/.config/openkylin-health/token"
export HEALTH_API_TOKEN="$(cat "$HOME/.config/openkylin-health/token")"
export HEALTH_BIND=虚拟机IP
export HEALTH_OUTPUT="$HOME/openkylin-health-reports"
"$RPA_PYTHON" scripts/serve.py
```

这是前台启动方式，关闭终端服务即停止。长期使用可参照 [systemd 模板](service.md)，在权限为 `600` 的环境文件中保存 `HEALTH_API_TOKEN`、`HEALTH_BIND`、`HEALTH_OUTPUT`。

`GET /health` 仅检查在线。`POST /inspect` 需要 `Authorization: Bearer <本机生成的值>`，请求体为 `{}`，不接受命令或路径参数。并发请求返回 409，执行失败返回 500，超时返回 504。

## 4. 平台接入

按 [Agent 配置](agent.md) 添加工具和工作流，再按 [Skillhub 发布安装](skillhub.md) 验证安装后的目录。不要用开发目录的结果替代安装包验收。
