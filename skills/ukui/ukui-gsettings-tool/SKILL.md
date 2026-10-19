---
name: ukui-gsettings-tool
description: A skill for exporting, inspecting and applying UKUI desktop gsettings presets, with fine-grained get/set support.
metadata:
  {
    "openclaw":
      {
        "requires": { "bins": ["gsettings", "python3"] }
      }
  }
---

# UKUI GSettings Tool Skill

## Description
A skill for managing UKUI desktop settings via gsettings/dconf. Use when user wants to configure UKUI desktop appearance, behavior, or system preferences programmatically.

## When to Use
- User mentions UKUI settings, desktop configuration, or gsettings
- User wants to change desktop appearance (theme, wallpaper, icons)
- User wants to adjust system behavior (power management, keyboard shortcuts, window behavior)
- User wants to automate UKUI configuration

## Tools
This skill provides the following tools:

### gsettings_get
Get a gsettings/dconf key value.

**Parameters:**
- `schema` (string, required): The gsettings schema (e.g., "org.ukui.control-center.power")
- `key` (string, required): The key name (e.g., "sleep-time-ac")

**Example:**
```bash
gsettings get org.ukui.control-center.power sleep-time-ac
```

### gsettings_set
Set a gsettings/dconf key value.

**Parameters:**
- `schema` (string, required): The gsettings schema
- `key` (string, required): The key name
- `value` (string, required): The value to set

**Example:**
```bash
gsettings set org.ukui.control-center.power sleep-time-ac 1800
```

### gsettings_list_schemas
List available gsettings schemas (filtered for UKUI).

**Parameters:**
- `filter` (string, optional): Filter schemas by keyword (e.g., "ukui", "power")

**Example:**
```bash
gsettings list-schemas | grep ukui
```

### gsettings_list_keys
List keys for a specific schema.

**Parameters:**
- `schema` (string, required): The gsettings schema

**Example:**
```bash
gsettings list-keys org.ukui.control-center.power
```

## Common UKUI Schemas

### Power Management
- `org.ukui.control-center.power` - Power settings
  - `sleep-time-ac` - Sleep delay on AC (seconds)
  - `sleep-time-battery` - Sleep delay on battery (seconds)
  - `screen-black-time-ac` - Screen black delay on AC
  - `screen-black-time-battery` - Screen black delay on battery
  - `lid-close-ac-action` - Action when lid closed on AC (suspend/hibernate/shutdown)
  - `lid-close-battery-action` - Action when lid closed on battery

### Appearance
- `org.ukui.style` - Theme and appearance
  - `gtk-theme` - GTK theme name
  - `icon-theme` - Icon theme name
  - `cursor-theme` - Cursor theme name
  - `font-name` - System font
- `org.ukui.background` - Desktop background
  - `picture-uri` - Wallpaper image URI
  - `picture-options` - Wallpaper scaling (zoom/stretch/centered/etc)

### Desktop Behavior
- `org.ukui.desktop` - Desktop settings
  - `workspace-names` - Workspace names
  - `num-workspaces` - Number of workspaces
- `org.ukui.wm.preferences` - Window manager preferences
  - `focus-mode` - Focus mode (click/sloppy/mouse)
  - `button-layout` - Window button layout

### Keyboard Shortcuts
- `org.ukui.settings-daemon.plugins.media-keys` - Media keys
- `org.ukui.desktop.keybindings` - Custom keybindings

## Examples

### Set Power Settings
```bash
# Set sleep time to 30 minutes on AC
gsettings set org.ukui.control-center.power sleep-time-ac 1800

# Set screen black time to 10 minutes on battery
gsettings set org.ukui.control-center.power screen-black-time-battery 600

# Set lid close action to suspend
gsettings set org.ukui.control-center.power lid-close-ac-action suspend
```

### Change Theme
```bash
# Set GTK theme
gsettings set org.ukui.style gtk-theme "ukui-dark"

# Set icon theme
gsettings set org.ukui.style icon-theme "ukui-icon-theme"

# Change wallpaper
gsettings set org.ukui.background picture-uri "file:///usr/share/backgrounds/ukui/default.jpg"
```

### Get Current Settings
```bash
# Check current power settings
gsettings get org.ukui.control-center.power sleep-time-ac
gsettings get org.ukui.control-center.power lid-close-ac-action

# Check current theme
gsettings get org.ukui.style gtk-theme
gsettings get org.ukui.background picture-uri
```

## Notes
- Some settings may require a session restart or logout/login to take effect
- Use `gsettings list-schemas | grep ukui` to discover all UKUI-related schemas
- For system-wide settings (affecting all users), use `gsettings` with `sudo` or edit `/etc/dconf/db/local.d/` files
- Changes are user-specific and stored in `~/.config/dconf/user`

## Troubleshooting
- If `gsettings` command not found, install `dconf-tools` package
- If changes don't take effect, try restarting the UKUI session or run `dconf update`
- For read-only schemas, check if you have proper permissions
