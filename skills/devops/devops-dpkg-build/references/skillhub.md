# SkillHub 发布与安装（开源 SkillHub 本地实例）

技能 `devops-dpkg-build`，本版 `1.0.1`，旧版保留对照。

## 打包发布

```bash
# ZIP 根目录直接含 SKILL.md / scripts / references / LICENSE（如有）
python3 -m zipfile -c /tmp/$NAME-1.0.1.zip .
# 登录后：
curl -X POST http://localhost:8080/api/v1/skills/global/publish \
  -F file=@/tmp/$NAME-1.0.1.zip -F visibility=PUBLIC -F confirmWarnings=true
```

版本状态为 `PUBLISHED` 后再下载安装。

## 安装后执行

```bash
curl -o /tmp/$NAME.zip http://localhost:8080/api/v1/skills/global/$NAME/versions/1.0.1/download
mkdir -p ~/installed-skills/$NAME-1.0.1 && python3 -m zipfile -e /tmp/$NAME.zip ~/installed-skills/$NAME-1.0.1
# 验证脚本，再将 systemd ExecStart 切到安装目录的 scripts/astron_bridge.py
```

详见 [astron-local-run.md](astron-local-run.md)。
