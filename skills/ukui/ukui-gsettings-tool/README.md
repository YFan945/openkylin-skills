# UKUI GSettings Tool

A skill for managing UKUI desktop settings via gsettings/dconf.

## Installation

This skill is now available in your local workspace at:
`~/.openclaw/workspace/skills/ukui-gsettings-tool/`

## Usage

When you need to configure UKUI desktop settings, this skill will be automatically activated. You can:

1. **Get current settings**: Check power management, theme, wallpaper, etc.
2. **Change settings**: Modify desktop appearance and behavior
3. **List available options**: Discover all UKUI-related gsettings schemas

## Examples

```bash
# Check power settings
gsettings get org.ukui.control-center.power sleep-time-ac

# Change wallpaper
gsettings set org.ukui.background picture-uri "file:///path/to/wallpaper.jpg"

# List all UKUI schemas
gsettings list-schemas | grep ukui
```

## Related Skills

This skill complements the existing UKUI control center GUI with programmatic access to settings.