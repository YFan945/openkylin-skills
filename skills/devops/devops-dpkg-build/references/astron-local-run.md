# 在 openKylin 本机经 Astron Agent 执行（本机执行桥）

Astron Agent 内置的 Skill 脚本执行只支持 E2B 云端沙箱。为保证脚本**在 openKylin 本机真实运行**，本技能附带一个本机执行桥
`scripts/astron_bridge.py`（Python 3 标准库，无第三方依赖），以 systemd 服务常驻，Astron 把它注册为 HTTP 工具，
工作流「开始 → 智能体（DeepSeek + 本技能 + 工具）→ 结束」中由智能体调用。

- 仅白名单动作：check / dry-run / build
- 鉴权：`Authorization: Bearer <BRIDGE_TOKEN>`（≥32 字符，仅存于本机 `/etc/okskills/devops-dpkg-build.env`，权限 600）
- 默认端口：18767；单并发（忙时返回 409）；输出截断 12000 字符
- 不执行任何写入系统的动作；源码目录必须位于 BRIDGE_ROOTS（默认 /tmp/okt）内，构建为 -us -uc 不签名

## 1. 安装为 systemd 服务

```bash
sudo mkdir -p /opt/okskills /etc/okskills
sudo cp -r <技能目录> /opt/okskills/devops-dpkg-build          # 或从 SkillHub 下载解压后的目录
TOKEN=$(python3 -c "import secrets;print(secrets.token_hex(24))")
printf 'BRIDGE_TOKEN=%s\nBRIDGE_PORT=18767\nBRIDGE_ROOTS=/tmp/okt\nPYTHONIOENCODING=utf-8\n' "$TOKEN" | sudo tee /etc/okskills/devops-dpkg-build.env >/dev/null
sudo chmod 600 /etc/okskills/devops-dpkg-build.env
sudo cp /opt/okskills/devops-dpkg-build/references/okskill-devops-dpkg-build-bridge.service /etc/systemd/system/   # 按需修改 User=
sudo systemctl daemon-reload && sudo systemctl enable --now okskill-devops-dpkg-build-bridge
curl -s localhost:18767/health
```

自测：

```bash
curl -s -H "Authorization: Bearer $TOKEN" -d '{"action":"check","path":"/tmp/okt/sample-hello"}' localhost:18767/run
```

## 2. 在 Astron Agent 中注册工具

工具 → 新建 HTTP 工具：地址 `http://<虚拟机IP>:18767/run`，方法 POST，Body 为 JSON（参数见上方白名单），
鉴权放 Header：`Authorization: Bearer <TOKEN>`。Astron 默认拦截私网地址，请只把**这台虚拟机的单个 IP** 加入
`IP_WHITE_LIST`（core-link 环境变量 / console 的 IP_WHITE_LIST 配置），不要放开整个网段。

## 3. 工作流

新建工作流：开始（AGENT_USER_INPUT）→ 智能体节点（模型 DeepSeek，挂载本技能与上述工具，提示词要求“必须调用工具获取本机真实输出，
不得编造”）→ 结束（输出智能体回答）。保存、调试、发布。导出的 DSL 见 `references/workflow.yml`（导入其他实例后需重新选择工具）。
