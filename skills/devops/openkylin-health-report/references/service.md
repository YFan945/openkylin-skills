# 用户服务模板

替换两处绝对路径，保存为 `~/.config/systemd/user/openkylin-health.service`。环境文件每行一个 `KEY=value`，不要写 `export`。然后运行 `systemctl --user daemon-reload` 和 `systemctl --user enable --now openkylin-health.service`。

```ini
[Unit]
Description=openKylin health report
After=network.target

[Service]
EnvironmentFile=%h/.config/openkylin-health/bridge.env
ExecStart=/ABSOLUTE/PATH/astron-rpa/.venv/bin/python /ABSOLUTE/PATH/openkylin-health-report/scripts/serve.py
Restart=on-failure
NoNewPrivileges=yes

[Install]
WantedBy=default.target
```
