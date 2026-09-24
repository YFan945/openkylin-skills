---
name: ukui-theme
description: Control openKylin UKUI themes: dark/light/auto switching, global theme settings, accent color, icon/cursor/sound themes, window corner radius, and Qt/GTK styles.
metadata:
  {
    "openclaw": { "os": ["linux"], "requires": { "bins": ["gdbus"] } },
  }
---

# UKUI Theme Settings

Set themes via D-Bus `org.ukui.Framework.UI.Theme`.

Base command:
```
gdbus call --session --dest org.ukui.Framework \
  --object-path /org/ukui/Framework/UI/Theme
```

## Queries

### Query current theme info
```
METHOD GetGlobalThemeName      — global theme name
METHOD GetThemeMode            — theme mode (0 = light, 1 = dark, 2 = auto)
METHOD GetThemeColor           — accent color
METHOD GetIconThemeName        — icon theme
```

### Query available lists
```
METHOD GetStyleThemeList       — available theme list
METHOD GetIconThemeList        — available icon theme list
METHOD GetCursorThemeList      — available cursor theme list
METHOD GetSoundThemeList       — available sound theme list
```

### Query Qt/GTK styles
```
METHOD GetQtStyleName
METHOD GetGtkStyleName
```

### Whether customized by the user
```
METHOD IsUserCustomized
```

## Theme Mode

### Set the theme mode
```
METHOD SetThemeMode uint32:{mode}
```
- `0` = light
- `1` = dark
- `2` = auto

## Global Theme

### Set the global theme
```
METHOD SetGlobalThemeName string:{name}
```
Example: `... --method org.ukui.Framework.UI.Theme.SetGlobalThemeName "Light-Seeking"`

## Accent Color

### Set the accent color (hex)
```
METHOD SetThemeColor string:{hexColor}
```
Example: `... --method org.ukui.Framework.UI.Theme.SetThemeColor "#2A88FE"`

## Icon Theme

### Set the icon theme
```
METHOD SetIconThemeName string:{name}
```
Example: `... --method org.ukui.Framework.UI.Theme.SetIconThemeName "ukui-icon-theme-default"`

## Window Corner Radius

### Set the window corner radius
```
METHOD SetWindowRadius string:{radius}
```
Example: `... --method org.ukui.Framework.UI.Theme.SetWindowRadius "8px"`

## Usage Examples

- "Switch to dark mode" / "Switch back to light mode"
- "Auto mode"
- "Change the accent color to blue #2A88FE"
- "What themes are available"
- "Switch to the Light-Seeking theme"
- "Change the window corner radius to 8px"
- "Change the icon theme to ukui-icon-theme-fashion"
