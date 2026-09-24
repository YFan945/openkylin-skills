---
name: ukui-effect
description: Control openKylin UKUI window effects: query and set window opacity and window background blur.
metadata:
  {
    "openclaw": { "os": ["linux"], "requires": { "bins": ["gdbus"] } },
  }
---

# UKUI Window Effects

Control window effects through D-Bus `org.ukui.Framework.UI.Effects`.

Base command:
```
gdbus call --session --dest org.ukui.Framework \
  --object-path /org/ukui/Framework/UI/Effects
```

## Window Opacity

### Query the current window opacity
```
METHOD org.ukui.Framework.UI.Effect.GetWindowOpacity
```

### Set the window opacity
```
METHOD org.ukui.Framework.UI.Effect.SetWindowOpacity uint32:{opacity}
```
Range: 0 (fully transparent) to 100 (fully opaque).
Example: `... --method org.ukui.Framework.UI.Effect.SetWindowOpacity 80`

## Window Background Blur

### Query the current blur state
```
METHOD org.ukui.Framework.UI.Effect.GetWindowBlur
```

### Enable/disable window background blur
```
METHOD org.ukui.Framework.UI.Effect.SetWindowBlur boolean:{enabled}
```

## Usage Examples

- "Set the opacity to 70"
- "Enable window background blur"
- "Disable background blur"
