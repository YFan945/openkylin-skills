# 截图失败排障手册

四种失败模式的成因、诊断与解决办法。所有结论均在 openKylin 3.0 上实测得到。

## 模式 1：黑屏（尺寸正常，肉眼全黑）

**现象**：`scrot` 截出来的 PNG 尺寸正确（如 1920×1080），打开是纯黑，
文件大小偏小（几 KB）。

**根因**：`scrot` 是**纯 X11 工具**。Wayland 会话下，Wayland 原生窗口的
内容不在 X server 的缓冲区里，`scrot` 抓到的就是一块空白。

> 注意：如果桌面是 **Wayland 与 X11 混合**（openKylin / UKUI 常见形态），
> X11 应用窗口可能能抓到，Wayland 原生窗口抓不到——表现是**时好时坏**，
> 很容易误判成"偶发 bug"。

**诊断**：

```bash
python3 scripts/shot_guard.py verify 你的图.png
# ❌ 颜色数仅 1（<3）——纯色/黑屏
```

**解决**：

1. 改用 Wayland 原生工具：

   ```bash
   sudo apt install grim
   python3 scripts/shot_guard.py snap out.png
   ```

   本工具的 `snap` 已经把 `grim` 排在 `scrot` 前面，并对结果做像素校验，
   黑图会自动换下一个后端。

2. 若只能用 `scrot`，请在纯 X11 会话（登录时选 "openKylin on Xorg"）下运行。

## 模式 2：截图不落盘

**现象**：按了 PrtSc，屏幕上看起来有截图操作，但全盘搜索 PNG **一个新增都没有**，
甚至盯了 40 分钟仍然零文件。

**根因**：麒麟截图工具 / UKUI 截图工具按下热键后进入**编辑预览态**，
**必须点「保存」按钮**（或用 Ctrl+S）才会写盘。在此之前图像只存在于剪贴板。

**诊断**：

```bash
python3 scripts/shot_guard.py wait ~/桌面/target.png
# ⏰ 超时 180 秒，没有检测到有效截图
```

**解决**：

```bash
# 用 wait 模式，它会盯着目标路径和常用目录
python3 scripts/shot_guard.py wait ~/桌面/target.png 300

# 然后手动截图 —— 记得在弹出界面点「保存」，存到它提示的那个路径
```

`wait` 还会扫描这些目录的新增图像并自动收录：
`~/桌面`、`~/Desktop`、`~/Pictures`、`~/图片`、`~/下载`、`~/Downloads`。

## 模式 3：多张图其实是同一张

**现象**：看起来截了三张不同的图，但发现它们的 **MD5 完全一样**，
而且真实尺寸往往是 1920×80 这类奇怪的值——因为区域截图时只框到窗口顶部那条。

**教训**：**「文件存在 + 不是纯黑」并不能证明图是对的。**
只按顶部一条截图框，截出来是一张合规但完全没用的图。

**诊断**：

```bash
python3 scripts/shot_guard.py verify a.png b.png c.png
# ❌ MD5 e8cd60bee67c 与已存的一张完全相同——这不是新截图
```

**解决**：重截时注意框选范围要**覆盖正文内容区**，不要只框标题栏。
截完用 `verify` 批量过一遍再归档。

## 模式 4：窄条 / 比例异常

**现象**：图存在、不是纯黑，但高度只有 80~100 px。

**诊断与解决**：本工具检查高度（< 120px 拒绝）和宽高比（> 12:1 拒绝）。
调整：

| 环境变量 | 作用 |
|---|---|
| `SHOT_REGION="0,0 1920x1080"` | 精确指定区域 |
| `SHOT_HALF=full` | 双屏时不裁剪，保留完整拼接图 |

## 会话环境问题

在 **ssh / tmux / 后台任务**里 `snap` 几乎必然失败。原因是缺 Wayland 会话变量：

```bash
# check 会检测并提示，按提示执行即可
export XDG_RUNTIME_DIR=/run/user/$(id -u)
export WAYLAND_DISPLAY=wayland-0
```

图形界面里打开的终端通常自动带这两个变量，`check` 会打印出来供确认：

```
 [会话变量]
   XDG_SESSION_TYPE   = wayland
   WAYLAND_DISPLAY    = wayland-0
   XDG_RUNTIME_DIR    = /run/user/1000
```

## 其他工具参考

| 工具 | 适用 | 备注 |
|---|---|---|
| `grim` | Wayland | **首选**，本工具默认 |
| `scrot` | X11 | Wayland 下产黑图 |
| `kylin-screenshot` | UKUI 自带 | 交互式，需手动保存 |
| `flameshot` | 通用 | 需自行安装，也是交互式的 |

命令行脚本场景只有 `grim` / `scrot` 可用，这也是本工具只内置这两个后端的原因。

## 自己动手：最小验证片段

若不想引入整个工具，这几行就能复现核心的黑屏判定：

```python
import struct, zlib

with open("shot.png", "rb") as f:
    d = f.read()
w, h = struct.unpack(">II", d[16:24])          # 尺寸
# 收集 IDAT 并解压后统计不同颜色数，< 3 即为纯色/黑屏
```

完整实现见 `scripts/shot_guard.py` 的 `decode_rows()` 与 `scan()`。
