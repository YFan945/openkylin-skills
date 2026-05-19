# 用户账户 (Account) 对话测试

## 测试流程

### 1. 查用户头像
> 我(uid=1000)的头像是什么

```
gdbus call --session --dest org.ukui.Framework \
  --object-path /org/ukui/Framework/CONFIG/Account \
  --method org.ukui.Framework.CONFIG.Account.GetIconFile 1000
```

### 2. 设置用户头像
> 给我换个头像

```
gdbus call --session --dest org.ukui.Framework \
  --object-path /org/ukui/Framework/CONFIG/Account \
  --method org.ukui.Framework.CONFIG.Account.SetIconFile 1000 "/path/to/avatar.png"
```

注：系统预设头像在 `/usr/share/ukui/faces/`，自定义头像存在 `/var/lib/AccountsService/icons/`

---

## 完整对话样例

**你**: 我头像是什么
**誩**: 当前头像路径：/var/lib/AccountsService/icons/user

**你**: 换个头像，用 /usr/share/ukui/faces/default.png
**誩**: ✅ 头像已更换
