---
name: ukui-wallpaper
description: Set openKylin UKUI desktop wallpapers: query/change the wallpaper image and set the wallpaper display mode (zoom/center/tile/stretch).
metadata:
  {
    "openclaw": { "os": ["linux"], "requires": { "bins": ["gdbus"] } },
  }
---

# UKUI Wallpaper Settings

Set the desktop wallpaper via D-Bus `org.ukui.Framework.UI.Background`.

Base command:
```
gdbus call --session --dest org.ukui.Framework \
  --object-path /org/ukui/Framework/UI/Wallpaper
```

## Wallpaper File

### Query the current wallpaper path
```
METHOD org.ukui.Framework.UI.Background.GetBackgroundFile
```

### Set the wallpaper
```
METHOD org.ukui.Framework.UI.Background.SetBackgroundFile string:{filePath}
```
Example: `... --method org.ukui.Framework.UI.Background.SetBackgroundFile "/usr/share/backgrounds/ukui/default.jpg"`

Common wallpaper directory: `/usr/share/backgrounds/`

## Display Mode

### Query the current wallpaper display mode
```
METHOD org.ukui.Framework.UI.Background.GetBackgroundOption
```

### Query the supported display modes
```
METHOD org.ukui.Framework.UI.Background.GetSupportedBackgroundOptions
```

### Set the wallpaper display mode
```
METHOD org.ukui.Framework.UI.Background.SetBackgroundOption string:{option}
```
Common options:
- `"zoomed"` — zoom (fill)
- `"centered"` — centered
- `"scaled"` — scaled to fit
- `"stretched"` — stretched
- `"tiled"` — tiled

## Usage Examples

- "What is the current wallpaper"
- "Change the wallpaper to /usr/share/backgrounds/xxx.jpg"
- "Change the wallpaper display mode to centered"
- "Change it to zoom"
