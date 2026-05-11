# UKUI 技能集

基于 UKUI Framework D-Bus 接口的桌面环境控制技能，用于 AI Agent 自动化操作 openKylin 桌面环境。

> **说明**：本技能集基于 UKUI 接口文档已实现接口整理，已排除标注为"待定义"、"待移除"、"未实现"、"二期计划"的接口。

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

---

## 📊 技能统计

| 分类 | 数量 |
|------|------|
| 设备控制 | 7 |
| 输入设备 | 3 |
| UI 个性化 | 5 |
| 系统操作 | 4 |
| **总计** | **19** |

---

## 🛠️ 目录结构

```
skills/ukui/
├── README.md                    # 本文件
├── ukui-screen/                 # 屏幕控制
│   └── SKILL.md
├── ukui-volume/                 # 音量控制
│   └── SKILL.md
├── ukui-bluetooth/              # 蓝牙控制
│   └── SKILL.md
├── ...                          # 其他技能
└── ukui-account/                # 账号信息
    └── SKILL.md
```

每个技能目录包含：
- `SKILL.md` — 技能说明，包含 D-Bus 接口路径、方法、参数及测试用例

---

## 📖 接口路径速查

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
