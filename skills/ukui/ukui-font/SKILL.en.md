---
name: ukui-font
description: Configure openKylin UKUI fonts: query/set the font family and font size (exact value or by level: small/medium/large/extra large).
metadata:
  {
    "openclaw": { "os": ["linux"], "requires": { "bins": ["gdbus"] } },
  }
---

# UKUI Font Settings

Configure fonts through D-Bus `org.ukui.Framework.UI.Font`.

Base command:
```
gdbus call --session --dest org.ukui.Framework \
  --object-path /org/ukui/Framework/UI/Font
```

## Font Family

### Query the current font
```
METHOD org.ukui.Framework.UI.Font.GetFontFamily
```

### Set the font
```
METHOD org.ukui.Framework.UI.Font.SetFontFamily string:{fontName}
```
Example: `... --method org.ukui.Framework.UI.Font.SetFontFamily "Noto Sans CJK SC"`

## Font Size

### Query the current font size
```
METHOD org.ukui.Framework.UI.Font.GetFontSize
```

### Set the font size (exact value)
```
METHOD org.ukui.Framework.UI.Font.SetFontSize double:{size}
```
Example: `... --method org.ukui.Framework.UI.Font.SetFontSize 12`

### Set the font size (by level)
```
METHOD org.ukui.Framework.UI.Font.SetFontSizeWithType string:{type}
```
Level values:
- `"s"` = 10px (small)
- `"m"` = 12px (medium)
- `"l"` = 13.5px (large)
- `"xl"` = 15px (extra large)

### Query the current font size level
```
METHOD org.ukui.Framework.UI.Font.GetFontSizeWithType
```

## Usage Examples

- "What font is currently in use?"
- "Change the font to Noto Sans CJK SC"
- "Set the font size to 12"
- "Change the font size to large"
- "Change the font size to medium"
