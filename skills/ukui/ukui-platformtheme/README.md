# UKUI 主题设置指南

> 📚 配置 UKUI 桌面环境的主题、图标、字体、壁纸等设置（切换主题配置、字体、壁纸等等）

---

## 🎨 三种预设主题

| 主题名称 | 风格 | 图标 | 强调色 | 光标 | 适合场景 |
|----------|------|------|--------|------|----------|
| **寻光** | 浅色 | 默认款 | 蓝色 #3790FA | 耀黑 | 白天/明亮环境 |
| **和印** | 深色 | 时尚款 | 紫色 #7873F5 | 印白 | 夜间/低光环境 |
| **启典** | 浅色 | 经典款 | 蓝色 #3790FA | 典蓝 | 传统风格偏好 |

---

## ⚡ 快速切换

完整命令见 [`references/主题速查.md`](references/主题速查.md#一键切换命令)

**快速参考**：
```bash
# 寻光 (浅色)
gsettings set org.ukui.style style-name "ukui-light" && \
gsettings set org.ukui.style icon-theme-name "ukui-icon-theme-default" && \
gsettings set org.ukui.style widget-theme-name "default" && \
gsettings set org.ukui.style theme-color "55, 144, 250, 1" && \
gsettings set org.ukui.peripherals-mouse cursor-theme "dark-sense"

# 和印 (深色)
gsettings set org.ukui.style style-name "ukui-dark" && \
gsettings set org.ukui.style icon-theme-name "ukui-icon-theme-fashion" && \
gsettings set org.ukui.style widget-theme-name "fashion" && \
gsettings set org.ukui.style theme-color "120,115,245,1" && \
gsettings set org.ukui.peripherals-mouse cursor-theme "DMZ-White"

# 启典 (经典)
gsettings set org.ukui.style style-name "ukui-light" && \
gsettings set org.ukui.style icon-theme-name "ukui-icon-theme-classical" && \
gsettings set org.ukui.style widget-theme-name "classical" && \
gsettings set org.ukui.style theme-color "55, 144, 250, 1" && \
gsettings set org.ukui.peripherals-mouse cursor-theme "blue-crystal"
```

---

## 📁 文档导航

| 文档 | 用途 | 何时阅读 |
|------|------|----------|
| [`README.md`](README.md) | 快速入门 | 首次使用 |
| [`references/主题速查.md`](references/主题速查.md) | 完整配置对照 | 切换主题时 |
| [`references/设置详解.md`](references/设置详解.md) | 设置项详解 | 自定义配置时 |
| [`references/常用命令.md`](references/常用命令.md) | 命令速查 | 日常查询/调试 |
| [`SKILL.md`](SKILL.md) | Skill 定义 | 开发者参考 |

---

## 💡 核心提示

| 项目 | 说明 |
|------|------|
| **生效方式** | 修改后需注销重新登录 |
| **权限要求** | 普通用户即可，无需 sudo |
| **字体大小** | 范围 10-15，推荐 12-13 |
| **窗口圆角** | `"12,8"` 圆润 / `"0,0"` 直角 |
| **透明度** | 35-100，越低越透明 |

---

## 🛠️ 实用工具

### 查询当前设置
```bash
echo "=== 当前主题 ===" && \
echo "风格：$(gsettings get org.ukui.style style-name)" && \
echo "图标：$(gsettings get org.ukui.style icon-theme-name)" && \
echo "颜色：$(gsettings get org.ukui.style theme-color)" && \
echo "光标：$(gsettings get org.ukui.peripherals-mouse cursor-theme)"
```

### 创建切换脚本
完整脚本见 [`references/常用命令.md`](references/常用命令.md#实用脚本)

---

## 🔧 故障排除

| 问题 | 解决方案 |
|------|----------|
| 设置不生效 | 注销重新登录 |
| 命令报错 | 检查 UKUI 是否安装 |
| 部分元素未变 | 重启窗口管理器 `ukui-window-switch` |
| 需要恢复默认 | 见 [`references/常用命令.md`](references/常用命令.md#重置设置) |

详细调试命令见 [`references/常用命令.md`](references/常用命令.md#故障排除)

---

**文档版本**: 1.0  
**适用系统**: Ubuntu Kylin / UKUI 桌面环境  
**最后更新**: 2026-03-26
