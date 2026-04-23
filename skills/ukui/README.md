# UKUI 技能集

基于 UKUI Framework D-Bus 接口的桌面环境控制技能，用于 AI Agent 自动化操作 openKylin 桌面环境。

> **说明**：本技能集基于 UKUI 接口文档一期已实现接口整理，已排除标注为"待定义"、"待移除"、"未实现"、"二期计划"的接口。

---

## 📁 技能分类

### 一、设备控制（12 个）

| 技能名称 | 功能描述 | 状态 |
|----------|----------|------|
| `ukui-power-mode` | 电源模式切换（性能/平衡/节能） | ✅ 已实现 |
| `ukui-battery` | 电量查询、电池状态 | ✅ 已实现 |
| `ukui-brightness` | 屏幕亮度调节 | ✅ 已实现 |
| `ukui-screen-mode` | 显示模式切换、多屏配置 | ✅ 已实现 |
| `ukui-bluetooth` | 蓝牙开关控制 | ✅ 已实现 |
| `ukui-wifi` | WiFi 开关控制 | ✅ 已实现 |
| `ukui-volume` | 音量控制与静音 | ✅ 已实现 |
| `ukui-keyboard-backlight` | 键盘背光控制 | ✅ 已实现 |
| `ukui-touchpad` | 触摸板开关 | ✅ 已实现 |

### 二、UI 个性化（6 个）

| 技能名称 | 功能描述 | 状态 |
|----------|----------|------|
| `ukui-theme` | 主题切换（深色/浅色） | ✅ 已实现 |
| `ukui-wallpaper` | 壁纸设置 | ✅ 已实现 |
| `ukui-font` | 字体大小调整 | ✅ 已实现 |
| `ukui-effect` | 窗口特效设置 | ✅ 已实现 |
| `ukui-panel` | 任务栏配置 | ✅ 已实现 |
| `ukui-osd` | OSD 通知显示 | ✅ 已实现 |

### 三、系统操作（10 个）

| 技能名称 | 功能描述 | 状态 |
|----------|----------|------|
| `ukui-session` | 关机/重启/锁屏/注销 | ✅ 已实现 |
| `ukui-launcher` | 快速启动（终端/浏览器/开始菜单） | ✅ 已实现 |
| `ukui-control-center` | 打开控制面板及指定页面 | ✅ 已实现 |
| `ukui-account` | 账号信息查询 | ✅ 已实现 |
| `ukui-locale` | 多语言区域切换 | ✅ 已实现 |

### 四、文件能力（2 个）

| 技能名称 | 功能描述 | 状态 |
|----------|----------|------|
| `ukui-file` | 文件常规操作 | ✅ 已实现 |
| `ukui-media` | MPRIS 多媒体控制 | ✅ 已实现 |

### 五、通知提醒（3 个）

| 技能名称 | 功能描述 | 状态 |
|----------|----------|------|
| `ukui-notification` | 桌面通知 | ✅ 已实现 |
| `ukui-tray` | 托盘图标管理 | ✅ 已实现 |
| `ukui-osd-progress` | OSD 进度条显示 | ✅ 已实现 |

### 六、AI 能力（3 个）

| 技能名称 | 功能描述 | 状态 |
|----------|----------|------|
| `ukui-ai-model` | AI 模型调用 | ✅ 已实现 |
| `ukui-ai-vision` | 图文分析 | ✅ 已实现 |
| `ukui-ai-writing` | 智能写作 | ✅ 已实现 |

### 七、其他（3 个）

| 技能名称 | 功能描述 | 状态 |
|----------|----------|------|
| `ukui-shortcut` | 快捷键配置管理 | ✅ 已实现 |
| `ukui-autostart` | 应用自启动管理 | ✅ 已实现 |

---

## 📊 技能统计

| 分类 | 数量 |
|------|------|
| 设备控制 | 9 |
| UI 个性化 | 6 |
| 系统操作 | 5 |
| 文件能力 | 2 |
| 通知提醒 | 3 |
| AI 能力 | 3 |
| 其他 | 2 |
| **总计** | **30** |

---

## 📖 接口规范

详细接口说明请参考 [UKUI接口技能规划](../../docs/UKUI接口技能规划.md)。

---

## 🛠️ 开发指南

每个技能目录结构：
```
ukui-xxx/
├── SKILL.md           # 技能说明（主文件）
├── config.json        # 配置参数
└── references/        # 参考资料
```

开发步骤：
1. 在此目录下创建技能子目录（如 `ukui-brightness/`）
2. 编写 `SKILL.md`，包含接口路径、方法、参数说明
3. 添加 `config.json` 配置默认参数
4. 更新本文件的技能列表状态

---

## ⚠️ 已排除的内容

以下接口标注为"待定义"、"待移除"、"未实现"或"二期计划"，不纳入本技能集：

- 打印机模块（待定义）
- 摄像头模块（待定义）
- 鼠标模块（二期计划）
- 触摸板模块（二期计划）
- USB模块（待定义）
- 位置模块（待定义）
- 传感器模块（待定义）
- CPU模块（待讨论）
- 文件索引搜索（待定义）
- 文件对话框功能（待移除）
- 屏幕截屏功能（待移除）
- 录屏功能（待移除）
- APP类应用信息查询（待定义）
- 多媒体类（待定义）
- 通知类（待定义）
- 配置类（待定义）
- 网络功能类（待定义）
- 模式切换类（待定义）

---

## 接口路径速查

| 服务 | 路径 |
|------|------|
| 电源 | `/org/ukui/Framework/Devices/Power` |
| 屏幕 | `/org/ukui/Framework/Devices/Screen` |
| 蓝牙 | `/org/ukui/Framework/Devices/Bluetooth` |
| WiFi | `/org/ukui/Framework/Devices/Wifi` |
| 声音 | `/org/ukui/Framework/Devices/Audio` |
| 键盘 | `/org/ukui/Framework/Devices/Keyboard` |
| 触摸板 | `/org/ukui/Framework/Devices/Touchpad` |
| 主题 | `/org/ukui/Framework/UI/Theme` |
| 壁纸 | `/org/ukui/Framework/UI/Wallpaper` |
| 字体 | `/org/ukui/Framework/UI/Font` |
| 特效 | `/org/ukui/Framework/UI/Effect` |
| 任务栏 | `/org/ukui/Framework/UI/Panel` |
| 会话 | `org.ukui.imp.session` |
| 快速启动 | `org.ukui.quick.start` |
| 文件 | `org.ukui.file` |
| 媒体 | `org.ukui.media` |
| 通知 | `org.ukui.notification` |
| AI | `org.ukui.ai` |
| 快捷键 | `org.ukui.shortcut` |
| 自启动 | `org.ukui.appautostart` |
