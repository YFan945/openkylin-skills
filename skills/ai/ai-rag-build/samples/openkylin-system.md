# openKylin 系统管理与 AI 子系统

## 系统信息

```bash
hostnamectl          # 查看系统版本
uname -r -m          # 内核版本和架构
cat /etc/os-release  # 发行版信息
```

openKylin 3.0 (huanghe)，基于 Linux 内核 7.0，支持 x86_64 / ARM64 / RISC-V / LoongArch。

## 系统更新

- 图形界面：「设置 → 更新」
- 命令行：`sudo apt update && sudo apt upgrade`

## 磁盘空间管理

```bash
df -h                           # 查看磁盘使用
du -sh /home/sr/* | sort -rh | head -20  # 找最大目录
lsblk                           # 查看块设备
```

## 网络配置

```bash
ip addr                         # 查看接口
sudo ip addr add 192.168.1.100/24 dev eth0  # 临时IP
nmcli device status            # NetworkManager 状态
```

图形界面：「设置 → 网络」配置有线/WiFi。

## 服务管理与日志

```bash
systemctl status nginx          # 查服务状态
systemctl restart docker       # 重启服务
systemctl list-units --failed   # 查失败服务
journalctl -u nginx --since "1h ago"  # 查日志
```

## AI 子系统与 AI SDK

openKylin 集成 AI 子系统，安装后可在「设置 → AI 模块管理」中配置模型。
AI SDK 提供：
- **向量化接口**（libkylin-coreai-embedding-dev，x86/arm）：768维 gte-base 模型
- **文本生成接口**（libkysdk-genai-nlp-dev）：端侧/云端/自定义模型
- Socket 路径：`/tmp/.kylin-ai-runtime-unix/1000/`

## Docker（麒麟定制）

Docker 不在标准 PATH，路径为 `/opt/system/bin/docker`：
```bash
/opt/system/bin/docker ps
/opt/system/bin/docker compose up -d
```

## UKUI 桌面

- 文件管理器：peony
- 终端：ukui-terminal
- 截图：grim（Wayland）
- 录屏：wf-recorder
