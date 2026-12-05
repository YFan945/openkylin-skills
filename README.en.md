# openKylin Skills Repository

[中文](README.md) | English

Stores skill documentation and tools for the openKylin community, enabling AI Agents to automate various kinds of tasks.

---

## 📁 Directory Structure

```
openkylin-skills/
├── README.md                          # This file
├── skills/                            # Skills directory
│   ├── ukui/                          # UKUI desktop environment skill set
│   │   └── README.md                  # UKUI skill index
│   ├── linux-generic/                 # Generic Linux skill set
│   │   └── README.md                  # Linux skill index
│   ├── devops/                        # DevOps skill set
│   │   └── README.md                  # DevOps skill index
│   ├── community/                     # Community contribution skill set
│   │   ├── proposed-monitor/          # PROPOSED branch monitoring skill
│   │   │   ├── SKILL.md               # Skill documentation (main file)
│   │   │   ├── config.json            # Configuration parameters
│   │   │   └── references/            # Reference materials
│   │   │       └── record_template.md
│   │   └── README.md                  # Community skill index
│   ├── ai/                            # AI/LLM skill set
│   │   └── README.md                  # AI skill index
│   └── domain/                        # Domain-specific skill set
│       └── README.md                  # Domain skill index
└── docs/                              # Documentation
    ├── how-to-add-skill.md            # How to add a new skill
    └── UKUI接口技能规划.md             # UKUI interface skill planning document
```

---

## 🛠️ Existing Skills

### UKUI Desktop Environment Control
See [UKUI Skill Set](skills/ukui/README.en.md) for details

| Category | Skill Count | Main Capabilities |
|------|----------|----------|
| Device control | 5 | Brightness, volume, WiFi, Bluetooth, power mode |
| UI personalization | 4 | Themes, wallpapers, taskbar, fonts |
| System operations | 2 | Quick launch, session management |
| File capabilities | 3 | Screenshot, screen recording, file search |
| Notifications | 1 | Desktop notifications |
| App management | 1 | App query and autostart management |

### Community Contribution Skills
See [Community Skill Set](skills/community/README.en.md) for details

| Category | Skill Count | Main Capabilities |
|------|----------|----------|
| Branch monitoring | 1 | PROPOSED branch change monitoring |

### Content Creation Skills
See [Domain Skill Set](skills/domain/README.en.md) for details

| Skill | Description | Status |
|----------|----------|------|
| `openkylin-cover` | WeChat official account cover image generation | ✅ Completed |
| `domain-mpwriter` | WeChat official account article creation and optimization | ✅ Completed |
| `ai-musecard` | Emotion quote illustration card generation (风语绘) | ✅ Completed |
| `ai-gridtale` | Grid hand-drawn story image generation (格语) | ✅ Completed |
| `ai-imgmuse` | AI drawing prompt generator (图片姬) | ✅ Completed |
| `ai-agnespaint` | AI image/video generation (Agnes画影) | ✅ Completed |

### Self-Exploration Skills
| Skill | Description | Status |
|----------|----------|------|
| `ai-selfdiscovery` | Self-exploration and self-mapping (见自己) | ✅ Completed |
| `ai-queshadow` | AI video storyboard script generation (雀影) | ✅ Completed |
| `ai-vomicgen` | Motion comic storyboard script generation (雀漫) | ✅ Completed |

### Investment & Finance Skills
| Skill | Description | Status |
|----------|----------|------|
| `domain-market-dawn` | All-day stock market news generation (破晓) | ✅ Completed |

### Generic Linux Skills
| Skill | Description | Status |
|----------|----------|------|
| `linux-browser-control` | Browser automation control (screenshot, reading, JS execution) | ✅ Completed |
| `linux-blaze-fan` | EC fan speed control (炽风) — probe interfaces, decide the approach, exponential-curve temperature control | ✅ Completed |
| `linux-apt` | apt package query, install, upgrade, cleanup and health check | ✅ Completed |
| [linux-disk-usage](skills/linux-generic/linux-disk-usage/README.en.md) | Read-only disk capacity and inode checks, with directory and file rankings | ✅ Completed |
| [linux-log-analysis](skills/linux-generic/linux-log-analysis/README.en.md) | Read-only system, kernel, and login log analysis | ✅ Completed |
| [linux-process-sampling](skills/linux-generic/linux-process-sampling/README.en.md) | Process-tree PSS, activity timelines, thread waits, and cgroup throttling | ✅ Completed |
| [linux-network-diagnosis](skills/linux-generic/linux-network-diagnosis/README.en.md) | Read-only local interface, IP, routing, DNS checks and single-target probing | Verified CLI on openKylin VM |
| [linux-systemd](skills/linux-generic/linux-systemd/README.en.md) | Read-only systemd service inspection and Plan-Confirm controlled start/stop/restart/reload | ✅ Completed (openKylin 3.0 VM 42/42 tests + KylinBot E2E passed) |

### DevOps Skills
See [DevOps skill set](skills/devops/README.md)

| Skill | Description | Status |
|----------|----------|------|
| `okbs-build-checker` | OKBS build status query | ✅ Completed |
| `devops-dpkg-build` | dpkg-buildpackage build and failure log analysis | ✅ Completed |

### Knowledge Management Skills
| Skill | Description | Status |
|----------|----------|------|
| `ai-reader` | AI book summarization and knowledge graph generation | ✅ Completed |
| `ai-memocap` | Memocap human-like memory system: hybrid recall, storage, forgetting, capsules and visualization | ✅ Completed |

### AI/LLM Skills
See [AI Skill Set](skills/ai/README.en.md) for details

| Skill | Description | Status |
|----------|----------|------|
| `cangjie-skill` | 仓颉 Skill: distill books/videos/podcasts into executable Skills toolkits | ✅ Completed |
| `ai-rag-build` | Dual-persona local RAG builder: one-sentence ingest, native 768-dim vectors + BM25 hybrid recall + knowledge graph | ✅ Completed |
| `ai-rag-optimize` | RAG retrieval diagnosis and optimization: pinpoint the failing stage, deliver an actionable plan | ✅ Completed |
| `ai-vector-db` | Vector database selection and management: sizing advice, HNSW tuning, index refresh, performance diagnosis | ✅ Completed |

---

## 📖 How to Use Skills

### Method 1: Conversational Installation (Recommended)

Just tell your OpenClaw Agent which skill to install, and it will handle it automatically:

```
Install the ukui-bluetooth skill from https://gitee.com/openkylin/openkylin-skills
```

### Method 2: CLI Command Installation

```bash

# Install from the Gitee repository (clone first, then copy to the skills directory)
git clone https://gitee.com/openkylin/openkylin-skills.git
cp -r openkylin-skills/skills/ukui/ukui-bluetooth ~/.openclaw/skills/
```

Or use the one-line installer, which understands several agent platforms:

```bash
# Install everything for WorkBuddy (user level, available in all projects)
curl -fsSL https://gitee.com/openkylin/openkylin-skills/raw/master/install.sh | bash -s -- --agent workbuddy

# Install one skill into the current project's .workbuddy/skills
curl -fsSL https://gitee.com/openkylin/openkylin-skills/raw/master/install.sh | bash -s -- --agent workbuddy-project --skill ukui-volume
```

| Platform | Flag | Default path | Layout |
|----------|------|--------------|--------|
| OpenClaw | `--agent openclaw` | `~/.openclaw/skills/` | `<category>/<skill>/` |
| Kylin Bot | `--agent kylin-bot` | `~/.kylinbot/workspace/skills/` | `<category>/<skill>/` |
| Claw | `--agent claw` | `~/.claw/skills/` | `<category>/<skill>/` |
| WorkBuddy (user) | `--agent workbuddy` | `~/.workbuddy/skills/` | `<skill>/` |
| WorkBuddy (project) | `--agent workbuddy-project` | `./.workbuddy/skills/` | `<skill>/` |
| Custom | `--target <path>` | user specified | `<category>/<skill>/` |

**WorkBuddy notes:** WorkBuddy identifies a skill by the `name` / `description` fields in `SKILL.md` frontmatter and silently ignores directories without them. The installer therefore (1) generates the missing frontmatter from the existing `# Title` + `## 技能描述` headings, and (2) names the destination folder after the declared `name` (e.g. `ukui/desktop` → `desktop-manager/`). Restart or reload WorkBuddy after installing user-level skills.

### Method 3: Manual Installation

Copy the corresponding skill directory into OpenClaw's skills directory:

```bash
cp -r skills/ukui/ukui-bluetooth ~/.openclaw/skills/
```

### Invoking Skills

Once installed, simply describe your need in the conversation to trigger the corresponding skill:

```
Turn on Bluetooth
Set the volume to 50%
Switch to the dark theme
```

You can also load it manually via the CLI:

```bash
openclaw skills load ukui-bluetooth
```

### Scheduled Execution

Create a scheduled task via Calendar and reference the skill in its description.

---

## 💬 Feedback and Support

Found an issue or have a suggestion? See [Feedback and Support](docs/feedback.md)

---

## 🤝 How to Contribute New Skills

Contributions of new skills from community members are welcome! See [How to Contribute a Skill](docs/how-to-add-skill.md).

### Directions for Contributable Skills

| Direction | Description |
|------|------|
| UKUI desktop environment | Desktop control skills such as brightness, volume, themes, and wallpapers |
| Generic Linux skills | Package management, service management, user management, disk management, etc. |
| Community contribution | PROPOSED monitoring, issue management, repository operations, etc. |
| DevOps | Build and compilation, CI/CD, Docker, automation scripts, etc. |
| AI/LLM | Prompt templates, Agent architecture, RAG implementations, etc. |
| Domain-specific | Documentation writing, security auditing, performance tuning, data analysis, content creation, etc. |

---

## 📚 Planning Documents

| Document | Description |
|------|------|
| [UKUI Interface Skill Planning](docs/UKUI接口技能规划.md) | Skill planning based on UKUI Framework D-Bus interfaces, covering device control, UI personalization, system operations, file capabilities, and other modules |

---

## 📜 License

MulanPSL-2.0 (Mulan Permissive Software License, Version 2)

Copyright (c) 2026 kiber234324

Licensed under the Mulan PSL v2.
You may obtain a copy of Mulan PSL v2 at:
http://license.coscl.org.cn/MulanPSL2

THIS SOFTWARE IS PROVIDED ON AN "AS IS" BASIS, WITHOUT WARRANTIES OF ANY KIND, EITHER EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO NON-INFRINGEMENT, MERCHANTABILITY OR FIT FOR A PARTICULAR PURPOSE.

---

## 👥 Maintainers

- Maintainer: kiber234324
