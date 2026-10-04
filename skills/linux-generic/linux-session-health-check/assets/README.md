# assets/ —— RPA CV 模板图目录

本目录用于存放 AstronRPA `CV.is_image_exist` / `CV.cv_click` 原子做锁屏/界面
判读时使用的**模板图片**。为避免隐私与版权问题，仓库**不提交任何真实桌面截图**，
模板需在被测机器本地采集。

## 采集方法

在目标桌面的真实会话中：

```bash
# Wayland（wlroots 系，含 openKylin UKUI / wlcom）
grim -t png locked-template.png                 # 全屏锁屏
grim -g 200,300,500,120 -t png locked-mark.png  # 或裁剪稳定标志区域

# X11
xwd -root -silent | convert xwd:- locked-template.png
```

建议：

- 优先裁剪**锁屏界面上稳定、不随时钟/壁纸变化的区域**（解锁提示条、输入框边框、
  锁屏蒙层），避免把当前时间、用户名、通知内容截入模板；
- 按分辨率/缩放率分别采集，文件名体现环境，如
  `locked-mark-ukui-wlcom-1920x1080-100.png`；
- 桌面（非锁屏）负样本可选采 1–2 张，用于降低误判；
- 模板与被测画面的缩放率必须一致（CV 模板匹配不做尺度不变）。

## 在 AstronRPA 中的用法

- `CV.is_image_exist`：输入本目录模板路径，返回是否在当前画面中匹配到，
  作为 `session_guard.py --lock-mode agent` 的无大模型自动化旁路；
- `CV.wait_image`：等待锁屏模板出现/消失，用于解锁动作的同步点；
- 匹配引擎为 AstronRPA engine 自带的 OpenCV（vision 组件），本技能不额外引入
  第三方依赖。

## .gitignore 约定

本目录仅提交本说明文件；`*.png` 已被技能目录 `.gitignore` 忽略，避免真实截图
（可能含用户名、主机名、窗口内容）误入公开仓库。如确需提交不含敏感信息的
通用示意图，使用 `.png` 外的说明性文件或先脱敏裁剪。
