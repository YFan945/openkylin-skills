---
name: ukui-account
description: Manage openKylin UKUI user accounts: query/set the user avatar.
metadata:
  {
    "openclaw": { "os": ["linux"], "requires": { "bins": ["gdbus"] } },
  }
---

# UKUI User Accounts

Manage user account settings through D-Bus `org.ukui.Framework.CONFIG.Account`.

Base command:
```
gdbus call --session --dest org.ukui.Framework \
  --object-path /org/ukui/Framework/CONFIG/Account
```

## Avatar

### Query the user avatar
```
METHOD org.ukui.Framework.CONFIG.Account.GetIconFile uint32:{uid}
```
Example: `... --method org.ukui.Framework.CONFIG.Account.GetIconFile 1000`

### Set the user avatar
```
METHOD org.ukui.Framework.CONFIG.Account.SetIconFile uint32:{uid} string:{filePath}
```
Example: `... --method org.ukui.Framework.CONFIG.Account.SetIconFile 1000 "/path/to/avatar.png"`

Notes:
- System preset avatars are located in `/usr/share/ukui/faces/`
- Custom avatars are stored in `/var/lib/AccountsService/icons/`
- The current user's UID is usually 1000

## Usage Examples

- "What is my avatar?"
- "Change my avatar to /usr/share/ukui/faces/default.png"
