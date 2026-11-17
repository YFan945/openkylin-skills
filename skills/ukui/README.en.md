# UKUI Skill Set

Desktop environment control skills based on the UKUI Framework D-Bus interfaces, enabling AI agents (such as OpenClaw) to automate the openKylin desktop environment.

> **Note**: This skill set is compiled from the implemented interfaces in the UKUI interface documentation. Interfaces marked as "to be defined", "to be removed", "not implemented", or "phase 2 plan" have been excluded.

---

## 🚀 Quick Start

### Option 1: Use within OpenClaw

OpenClaw uses a skill system compatible with AgentSkills. Each skill is a directory containing a `SKILL.md`. UKUI skills can be integrated into OpenClaw directly.

#### 1. Install the skills

Clone this repository into the OpenClaw skills directory:

```bash
# Option A: install as a global skill (available to all agents)
git clone https://gitee.com/openkylin/openkylin-skills.git
cp -r openkylin-skills/skills/ukui/* ~/.openclaw/skills/

# Option B: install as a workspace skill (available to the current project only)
cp -r openkylin-skills/skills/ukui/* ./skills/

# Option C: configure via extraDirs (no file copying)
# Add the following to ~/.openclaw/openclaw.json:
# {
#   "skills": {
#     "load": {
#       "extraDirs": ["/path/to/openkylin-skills/skills/ukui"]
#     }
#   }
# }
```

#### 2. Verify that the skills are loaded

```bash
openclaw status
# ukui-screen, ukui-volume, and other skills should be listed as loaded
```

#### 3. Use via conversation

After installation, trigger the skills with natural language in chat:

```
User: Set the screen brightness to 60%
OpenClaw: Primary screen brightness set to 60% (using the ukui-screen skill)

User: Switch to the dark theme
OpenClaw: Switched to the dark theme (using the ukui-theme skill)

User: Connect to WiFi "MyHome"
OpenClaw: Connected to WiFi "MyHome" (using the ukui-wifi skill)
```

### Option 2: Use D-Bus commands directly

Without OpenClaw, you can call the UKUI D-Bus interfaces directly from a terminal with the `gdbus` command:

```bash
# Query the brightness
gdbus call --session --dest org.ukui.Framework \
  --object-path /org/ukui/Framework/Devices/Screen \
  --method org.ukui.Framework.Devices.Screen.GetPrimaryScreenBrightness

# Set the brightness to 60
gdbus call --session --dest org.ukui.Framework \
  --object-path /org/ukui/Framework/Devices/Screen \
  --method org.ukui.Framework.Devices.Screen.SetPrimaryScreenBrightness 60

# Switch to the dark theme
gdbus call --session --dest org.ukui.Framework \
  --object-path /org/ukui/Framework/UI/Theme \
  --method org.ukui.Framework.UI.Theme.SetThemeType "dark"
```

Each skill's `SKILL.md` contains complete D-Bus invocation examples.

---

## 📁 Skill Categories

### 1. Device Control (7)

| Skill | Description | Doc Status |
|----------|----------|----------|
| [`ukui-screen`](ukui-screen/SKILL.en.md) | Screen brightness, display mode switching, multi-screen configuration | 📄 Added |
| [`ukui-volume`](ukui-volume/SKILL.en.md) | Volume control and mute | 📄 Added |
| [`ukui-bluetooth`](ukui-bluetooth/SKILL.en.md) | Bluetooth on/off control | 📄 Added |
| [`ukui-wifi`](ukui-wifi/SKILL.en.md) | WiFi on/off control | 📄 Added |
| [`ukui-lan`](ukui-lan/SKILL.en.md) | Wired network control | 📄 Added |
| [`ukui-power`](ukui-power/SKILL.en.md) | Power mode switching, battery level, battery status | 📄 Added |
| [`ukui-keyboard-backlight`](ukui-keyboard-backlight/SKILL.en.md) | Keyboard backlight control | 📄 Added |

### 2. Input Devices (3)

| Skill | Description | Doc Status |
|----------|----------|----------|
| [`ukui-touchpad`](ukui-touchpad/SKILL.en.md) | Touchpad on/off and settings | 📄 Added |
| [`ukui-mouse`](ukui-mouse/SKILL.en.md) | Mouse settings (handedness, speed, etc.) | 📄 Added |
| [`ukui-shortcut`](ukui-shortcut/SKILL.en.md) | Shortcut configuration management | 📄 Added |

### 3. UI Personalization (5)

| Skill | Description | Doc Status |
|----------|----------|----------|
| [`ukui-theme`](ukui-theme/SKILL.en.md) | Theme switching (dark/light) | 📄 Added |
| [`ukui-wallpaper`](ukui-wallpaper/SKILL.en.md) | Wallpaper settings | 📄 Added |
| [`ukui-font`](ukui-font/SKILL.en.md) | Font size adjustment | 📄 Added |
| [`ukui-effect`](ukui-effect/SKILL.en.md) | Window effect settings | 📄 Added |
| [`ukui-panel`](ukui-panel/SKILL.en.md) | Taskbar (panel) configuration | 📄 Added |

### 4. System Operations (4)

| Skill | Description | Doc Status |
|----------|----------|----------|
| [`ukui-navigation`](ukui-navigation/SKILL.en.md) | Session management, quick launch, control panel | 📄 Added |
| [`ukui-datetime`](ukui-datetime/SKILL.en.md) | Date and time settings | 📄 Added |
| [`ukui-account`](ukui-account/SKILL.en.md) | Account information queries | 📄 Added |
| [`ukui-osd`](ukui-osd/SKILL.en.md) | OSD notification display | 📄 Added |

---

## 📊 Skill Statistics

| Category | Count |
|------|------|
| Device Control | 7 |
| Input Devices | 3 |
| UI Personalization | 5 |
| System Operations | 4 |
| **Total** | **19** |

---

## 🛠️ Skill Directory Structure

```
skills/ukui/
├── README.md                    # This file (Chinese version)
├── ukui-screen/                 # Display control
│   └── SKILL.md                 # Skill doc (D-Bus interfaces, parameters, examples)
├── ukui-volume/                 # Volume control
│   └── SKILL.md
├── ...
└── ukui-account/                # Account information
    └── SKILL.md
```

Each `SKILL.md` contains:
- **Natural language trigger examples** — what users might say
- **D-Bus interface paths** — service names, object paths, method names
- **Parameter descriptions** — inputs and return values of each method
- **gdbus command examples** — commands that can be run in a terminal directly

---

## 📖 D-Bus Interface Path Quick Reference

| Feature | D-Bus Path |
|------|-----------|
| Display | `/org/ukui/Framework/Devices/Screen` |
| Audio | `/org/ukui/Framework/Devices/Audio` |
| Bluetooth | `/org/ukui/Framework/Devices/Bluetooth` |
| WiFi | `/org/ukui/Framework/Devices/Wifi` |
| Wired network | `/org/ukui/Framework/Devices/Lan` |
| Power | `/org/ukui/Framework/Devices/Power` |
| Keyboard | `/org/ukui/Framework/Devices/Keyboard` |
| Touchpad | `/org/ukui/Framework/Devices/Touchpad` |
| Mouse | `/org/ukui/Framework/Devices/Mouse` |
| Theme | `/org/ukui/Framework/UI/Theme` |
| Wallpaper | `/org/ukui/Framework/UI/Wallpaper` |
| Font | `/org/ukui/Framework/UI/Font` |
| Effects | `/org/ukui/Framework/UI/Effect` |
| Taskbar | `/org/ukui/Framework/UI/Panel` |
| OSD | `/org/ukui/Framework/UI/OsdServer` |
| Date and time | `/org/ukui/Framework/UI/Datetime` |

The D-Bus service name for all interfaces is `org.ukui.Framework`.

---

## 🔧 OpenClaw Skill Integration Guide

### Skill loading priority

OpenClaw loads skills from the following locations (in descending priority):

1. **Workspace skills**: `<workspace>/skills/` — available to the current agent only
2. **Project agent skills**: `<workspace>/.agents/skills/` — shared within the project
3. **Personal agent skills**: `~/.agents/skills/` — shared by all agents on the machine
4. **Global skills**: `~/.openclaw/skills/` — available to all agents
5. **Built-in skills**: shipped with the OpenClaw installation package
6. **Extra directories**: configured via `skills.load.extraDirs`

> Skills with the same name are overridden by priority; workspace skills have the highest priority.

### Configuration in openclaw.json

```json
{
  "skills": {
    "entries": {
      "ukui-screen": { "enabled": true },
      "ukui-volume": { "enabled": true },
      "ukui-bluetooth": { "enabled": true },
      "ukui-wifi": { "enabled": true },
      "ukui-theme": { "enabled": true },
      "ukui-power": { "enabled": true }
    }
  }
}
```

### Platform restrictions

UKUI skills are available on Linux only, since they depend on the UKUI Framework D-Bus services. You can restrict the loading platform via the SKILL.md metadata:

```yaml
metadata:
  openclaw:
    os: ["linux"]
```

---

## ⚠️ Planned Skills

The following skills are planned but not yet documented:

- `ukui-notification` — desktop notifications
- `ukui-tray` — tray icon management
- `ukui-file` — file operations
- `ukui-media` — MPRIS media control
- `ukui-ai-model` — AI model invocation
- `ukui-ai-vision` — image-text analysis
- `ukui-ai-writing` — AI writing
- `ukui-locale` — multi-language locale switching

---

## 📝 Contributing

1. Fork the [openkylin/openkylin-skills](https://gitee.com/openkylin/openkylin-skills) repository
2. Create a new skill subdirectory under `skills/ukui/`
3. Write a `SKILL.md` including interface paths, methods, parameter descriptions, and examples
4. Update the skill list in this README
5. Submit a PR
