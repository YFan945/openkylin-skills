# Skillhub 发布与安装

使用讯飞开源 Skillhub 本地实例。技能名 `openkylin-health-report`，本版 `0.2.0`，旧版 `0.1.0` 保留作版本对照。

## 打包和发布

在技能根目录运行：

```bash
python3 scripts/package_skill.py --output /tmp/openkylin-health-report-0.2.0.zip
```

ZIP 根目录直接包含 `SKILL.md`、`scripts/`、`references/`、`LICENSE.txt`、`preview.png`。打包脚本只收集交付文件，不带 `.env`、缓存或安装包。

登录本地 Skillhub，进入技能发布页，选择 `global` 命名空间并上传 ZIP。使用有发布权限的账号，根据平台显示完成审核或直接发布。版本状态为 `PUBLISHED` 后再做下载安装验证。

已验证发布接口：`POST /api/v1/skills/global/publish`，multipart 字段为 `file`、`visibility`。网页登录会话同时需要平台 CSRF 信息，凭据不要写入技能文件。

## 安装后执行

在技能详情页选择 `0.2.0` 下载安装包，并解压到新目录：

```bash
mkdir -p "$HOME/installed-skills/openkylin-health-report-0.2.0"
cd "$HOME/installed-skills/openkylin-health-report-0.2.0"
python3 -m zipfile -e /tmp/openkylin-health-report-0.2.0.zip .
"$RPA_PYTHON" scripts/run_native.py --output "$HOME/openkylin-health-reports"
```

本地下载路径为 `/api/v1/skills/global/openkylin-health-report/versions/0.2.0/download`。

将巡检服务的启动路径切换到安装目录，再从 Agent 运行工作流，核对返回编号与新报告目录。这一步验证“发布 → 下载 → 安装 → Agent 调用 → 原生执行 → 报告”。

更新时递增 `SKILL.md` 中的 `metadata.version`，重新打包发布，保留旧版本。
