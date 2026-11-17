# UKUI 技能集

基于 UKUI Framework D-Bus 接口的桌面环境控制技能，用于 AI Agent（如 OpenClaw）自动化操作 openKylin 桌面环境。

> **说明**：本技能集基于 UKUI 接口文档已实现接口整理，已排除标注为"待定义"、"待移除"、"未实现"、"二期计划"的接口。

---

## 🚀 快速使用

### 方式一：在 OpenClaw 中使用

OpenClaw 使用与 AgentSkills 兼容的技能体系，每个技能是一个包含 `SKILL.md` 的目录。UKUI 技能可直接集成到 OpenClaw 中。

#### 1. 安装技能

将本仓库克隆到 OpenClaw 的技能目录：

```bash
# 方式A：安装为全局技能（所有 Agent 可用）
git clone https://gitee.com/openkylin/openkylin-skills.git
cp -r openkylin-skills/skills/ukui/* ~/.openclaw/skills/

# 方式B：安装为工作区技能（仅当前项目可用）
cp -r openkylin-skills/skills/ukui/* ./skills/

# 方式C：通过 extraDirs 配置（不复制文件）
# 在 ~/.openclaw/openclaw.json 中添加：
# {
#   "skills": {
#     "load": {
#       "extraDirs": ["/path/to/openkylin-skills/skills/ukui"]
#     }
#   }
# }
```

#### 2. 验证技能加载

```bash
openclaw status
# 应能看到 ukui-screen、ukui-volume 等技能已加载
```

#### 3. 通过对话使用

安装后，直接在聊天中用自然语言触发技能：

```
用户：把屏幕亮度调到60%
OpenClaw：已将主屏亮度设置为60%（调用 ukui-screen 技能）

用户：切换到深色主题
OpenClaw：已切换为深色主题（调用 ukui-theme 技能）

用户：连接WiFi "MyHome"
OpenClaw：已连接 WiFi "MyHome"（调用 ukui-wifi 技能）
```

### 方式二：直接使用 D-Bus 命令

不依赖 OpenClaw，可直接在终端中使用 `gdbus` 命令调用 UKUI D-Bus 接口：

```bash
# 查询亮度
gdbus call --session --dest org.ukui.Framework \
  --object-path /org/ukui/Framework/Devices/Screen \
  --method org.ukui.Framework.Devices.Screen.GetPrimaryScreenBrightness

# 设置亮度为60
gdbus call --session --dest org.ukui.Framework \
  --object-path /org/ukui/Framework/Devices/Screen \
  --method org.ukui.Framework.Devices.Screen.SetPrimaryScreenBrightness 60

# 切换深色主题
gdbus call --session --dest org.ukui.Framework \
  --object-path /org/ukui/Framework/UI/Theme \
  --method org.ukui.Framework.UI.Theme.SetThemeType "dark"
```

每个技能的 `SKILL.md` 中都包含完整的 D-Bus 调用示例。

---

## 📁 技能分类

### 一、设备控制（7 个）

| 技能名称 | 功能描述 | 文档状态 |
|----------|----------|----------|
| [`ukui-screen`](ukui-screen/SKILL.md) | 屏幕亮度调节、显示模式切换、多屏配置 | 📄 已添加 |
| [`ukui-volume`](ukui-volume/SKILL.md) | 音量控制与静音 | 📄 已添加 |
| [`ukui-bluetooth`](ukui-bluetooth/SKILL.md) | 蓝牙开关控制 | 📄 已添加 |
| [`ukui-wifi`](ukui-wifi/SKILL.md) | WiFi 开关控制 | 📄 已添加 |
| [`ukui-lan`](ukui-lan/SKILL.md) | 有线网络控制 | 📄 已添加 |
| [`ukui-power`](ukui-power/SKILL.md) | 电源模式切换、电量查询、电池状态 | 📄 已添加 |
| [`ukui-keyboard-backlight`](ukui-keyboard-backlight/SKILL.md) | 键盘背光控制 | 📄 已添加 |

### 二、输入设备（3 个）

| 技能名称 | 功能描述 | 文档状态 |
|----------|----------|----------|
| [`ukui-touchpad`](ukui-touchpad/SKILL.md) | 触摸板开关与设置 | 📄 已添加 |
| [`ukui-mouse`](ukui-mouse/SKILL.md) | 鼠标设置（左右手、速度等） | 📄 已添加 |
| [`ukui-shortcut`](ukui-shortcut/SKILL.md) | 快捷键配置管理 | 📄 已添加 |

### 三、UI 个性化（5 个）

| 技能名称 | 功能描述 | 文档状态 |
|----------|----------|----------|
| [`ukui-theme`](ukui-theme/SKILL.md) | 主题切换（深色/浅色） | 📄 已添加 |
| [`ukui-wallpaper`](ukui-wallpaper/SKILL.md) | 壁纸设置 | 📄 已添加 |
| [`ukui-font`](ukui-font/SKILL.md) | 字体大小调整 | 📄 已添加 |
| [`ukui-effect`](ukui-effect/SKILL.md) | 窗口特效设置 | 📄 已添加 |
| [`ukui-panel`](ukui-panel/SKILL.md) | 任务栏配置 | 📄 已添加 |

### 四、系统操作（4 个）

| 技能名称 | 功能描述 | 文档状态 |
|----------|----------|----------|
| [`ukui-navigation`](ukui-navigation/SKILL.md) | 会话管理、快速启动、控制面板 | 📄 已添加 |
| [`ukui-datetime`](ukui-datetime/SKILL.md) | 时间日期设置 | 📄 已添加 |
| [`ukui-account`](ukui-account/SKILL.md) | 账号信息查询 | 📄 已添加 |
| [`ukui-osd`](ukui-osd/SKILL.md) | OSD 通知显示 | 📄 已添加 |

### 五、统一控制（1 个）

| 技能名称 | 功能描述 | 文档状态 |
|----------|----------|----------|
| [`ukui-system-control`](ukui-system-control/SKILL.md) | 统一系统控制：音量/屏幕/电源/触摸板/任务栏/键盘/鼠标/OSD/导航/快捷键/网络/蓝牙 | 📄 已添加 |

---

## 📊 技能统计

| 分类 | 数量 |
|------|------|
| 设备控制 | 7 |
| 输入设备 | 3 |
| UI 个性化 | 5 |
| 系统操作 | 4 |
| 统一控制 | 1 |
| **总计** | **20** |

---

## 🛠️ 技能目录结构

```
skills/ukui/
├── README.md                    # 本文件
├── ukui-screen/                 # 屏幕控制
│   └── SKILL.md                 # 技能说明（D-Bus接口、参数、示例）
├── ukui-volume/                 # 音量控制
│   └── SKILL.md
├── ...
└── ukui-account/                # 账号信息
    └── SKILL.md
```

每个 `SKILL.md` 包含：
- **自然语言触发示例** — 用户可能说的话
- **D-Bus 接口路径** — 服务名、对象路径、方法名
- **参数说明** — 每个方法的入参和返回值
- **gdbus 命令示例** — 可直接在终端执行的命令

---

## 📖 D-Bus 接口路径速查

| 服务 | D-Bus 路径 |
|------|-----------|
| 屏幕 | `/org/ukui/Framework/Devices/Screen` |
| 音频 | `/org/ukui/Framework/Devices/Audio` |
| 蓝牙 | `/org/ukui/Framework/Devices/Bluetooth` |
| WiFi | `/org/ukui/Framework/Devices/Wifi` |
| 有线网络 | `/org/ukui/Framework/Devices/Lan` |
| 电源 | `/org/ukui/Framework/Devices/Power` |
| 键盘 | `/org/ukui/Framework/Devices/Keyboard` |
| 触摸板 | `/org/ukui/Framework/Devices/Touchpad` |
| 鼠标 | `/org/ukui/Framework/Devices/Mouse` |
| 主题 | `/org/ukui/Framework/UI/Theme` |
| 壁纸 | `/org/ukui/Framework/UI/Wallpaper` |
| 字体 | `/org/ukui/Framework/UI/Font` |
| 特效 | `/org/ukui/Framework/UI/Effect` |
| 任务栏 | `/org/ukui/Framework/UI/Panel` |
| OSD | `/org/ukui/Framework/UI/OsdServer` |
| 时间日期 | `/org/ukui/Framework/UI/Datetime` |

所有接口的 D-Bus 服务名均为 `org.ukui.Framework`。

---

## 🔧 OpenClaw 技能集成指南

### 技能加载优先级

OpenClaw 从以下位置加载技能（优先级从高到低）：

1. **工作区技能**：`<workspace>/skills/` — 仅当前 Agent 可用
2. **项目 Agent 技能**：`<workspace>/.agents/skills/` — 项目内共享
3. **个人 Agent 技能**：`~/.agents/skills/` — 本机所有 Agent 共享
4. **全局技能**：`~/.openclaw/skills/` — 所有 Agent 可用
5. **内置技能**：随 OpenClaw 安装包分发
6. **额外目录**：通过 `skills.load.extraDirs` 配置

> 同名技能按优先级覆盖，工作区技能优先级最高。

### 在 openclaw.json 中配置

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

### 平台限制

UKUI 技能仅在 Linux 系统上可用，因为依赖 UKUI Framework D-Bus 服务。可通过 SKILL.md 的元数据限制加载平台：

```yaml
metadata:
  openclaw:
    os: ["linux"]
```

---

## ⚠️ 待补充的技能

以下技能已规划但尚未添加文档：

- `ukui-notification` — 桌面通知
- `ukui-tray` — 托盘图标管理
- `ukui-file` — 文件操作
- `ukui-media` — MPRIS 多媒体控制
- `ukui-ai-model` — AI 模型调用
- `ukui-ai-vision` — 图文分析
- `ukui-ai-writing` — 智能写作
- `ukui-locale` — 多语言区域切换

---

## 📝 参与贡献

1. Fork [openkylin/openkylin-skills](https://gitee.com/openkylin/openkylin-skills) 仓库
2. 在 `skills/ukui/` 下创建新的技能子目录
3. 编写 `SKILL.md`，包含接口路径、方法、参数说明和示例
4. 更新本 README 的技能列表
5. 提交 PR
