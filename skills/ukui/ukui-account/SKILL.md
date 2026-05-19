---
name: ukui-account
description: 管理 openKylin UKUI 用户账户：查询/设置用户头像。
metadata:
  {
    "openclaw": { "os": ["linux"], "requires": { "bins": ["gdbus"] } },
  }
---

# UKUI 用户账户

通过 D-Bus `org.ukui.Framework.CONFIG.Account` 管理用户账户设置。

基础命令：
```
gdbus call --session --dest org.ukui.Framework \
  --object-path /org/ukui/Framework/CONFIG/Account
```

## 头像

### 查询用户头像
```
METHOD org.ukui.Framework.CONFIG.Account.GetIconFile uint32:{uid}
```
例：`... --method org.ukui.Framework.CONFIG.Account.GetIconFile 1000`

### 设置用户头像
```
METHOD org.ukui.Framework.CONFIG.Account.SetIconFile uint32:{uid} string:{filePath}
```
例：`... --method org.ukui.Framework.CONFIG.Account.SetIconFile 1000 "/path/to/avatar.png"`

注意：
- 系统预设头像在 `/usr/share/ukui/faces/`
- 自定义头像存在 `/var/lib/AccountsService/icons/`
- 当前用户 UID 通常为 1000

## 使用示例

- "我的头像是什么"
- "换个头像，用 /usr/share/ukui/faces/default.png"
