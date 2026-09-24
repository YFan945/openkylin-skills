---
name: ukui-panel
description: Configure the openKylin UKUI taskbar (panel): position (bottom/top/left/right), size (small/medium/large), icon merging, auto-hide, locking, multi-screen display, tray, and search/task view buttons.
metadata:
  {
    "openclaw": { "os": ["linux"], "requires": { "bins": ["gdbus"] } },
  }
---

# UKUI Taskbar (Panel) Settings

Configure the taskbar (panel) via D-Bus `org.ukui.Framework.UI.Panel`.

Base command:
```
gdbus call --session --dest org.ukui.Framework \
  --object-path /org/ukui/Framework/UI/Panel
```

## Position

### Query the panel position
```
METHOD GetPanelLocation
```
Return values: 0 = bottom, 1 = top, 2 = left, 3 = right

### Set the panel position
```
METHOD SetPanelLocation uint32:{location}
```

## Size

### Query/set the panel size policy
```
METHOD GetPanelSizePolicy
METHOD SetPanelSizePolicy uint32:{size}
```
- 0 = small
- 1 = medium
- 2 = large

## Icon Merging

### Query/set the icon merging policy
```
METHOD GetMergeIcons
METHOD SetMergeIcon uint32:{mode}
```
- 0 = never merge
- 1 = always merge
- 2 = merge when the taskbar is full

## Auto-hide

### Query/set auto-hide
```
METHOD GetPanelAutoHide
METHOD SetPanelAutoHide boolean:{enabled}
```

## Locking

### Query/set the panel lock
```
METHOD GetPanelLockState
METHOD SetPanelLockState boolean:{locked}
```

## Multi-screen

### Show the panel on all screens
```
METHOD GetShowPanelOnAllScreens
METHOD SetShowPanelOnAllScreens boolean:{enabled}
```

### Show the system tray on all panels
```
METHOD SetShowSystemTrayOnAllPanels boolean:{enabled}
```

## Taskbar Icons

### Workspace scope for taskbar icons
```
METHOD SetTaskBarIconsShowedOn uint32:{scope}
```
- 0 = current workspace only
- 1 = all workspaces

## Button Visibility

### Show/hide the task view button
```
METHOD SetShowTaskView boolean:{enabled}
```

### Show/hide the search button
```
METHOD SetShowSearch boolean:{enabled}
```

## Usage Examples

- "Make the taskbar larger"
- "Auto-hide the taskbar"
- "Move the taskbar to the top"
- "Always merge icons"
- "Lock the taskbar"
- "Show the taskbar on all screens"
- "Show the search and task view buttons"
