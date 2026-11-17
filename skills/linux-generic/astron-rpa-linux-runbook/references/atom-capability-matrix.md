# AstronRPA 原子能力在 Linux（openKylin）的可用性分级

本文回答一个问题：**AstronRPA 的 300+ 原子能力，哪些在 openKylin/Linux 上
可以直接用，哪些有通道限制，哪些是 Windows 专属。**

## 1. 证据方法与边界

- 来源：`github.com/iflytek/astron-rpa` 主分支浅克隆（2026-09-28），
  `engine/components/` 下 25 个 Python 组件；
- 方法：
  1. 读取随 Astron Agent 仓库分发的 RPA 原子字典
     （`c_atom_meta_new_data.sql`，316 个顶层原子条目）；
  2. 对每个组件 `src/` 全量 py 文件做静态标记计数（`sys.platform=='win32'`
     分支、`win32api/win32gui/win32con` 导入、`pynput`、`pyautogui`、
     `subprocess`、`linux` 标记）；
  3. 对关键组件阅读实现源码（system/input/vision/script/pdf/database/
     software/dialog/ai）确认分支语义；
- **边界：静态证据，未在 openKylin 真机逐原子动态运行。** 标 "*" 的级别为
  据源码推断，落地前应在目标机冒烟。官方 `docs/RISCV64.md` 也明确：Windows
  桌面客户端与自动化引擎不在 RISC-V 支持范围内，RISC-V 当前仅服务端
  resource-service 镜像。

## 2. 分级定义

| 级 | 含义 |
|----|------|
| **A** | 纯 Python / 显式 Linux 分支，无桌面平台 API 依赖；Linux 可直接运行（外部命令/密钥等自备） |
| **B** | 有 Linux 路径，但依赖 X11 或外部命令/守护进程；纯 Wayland 需按通道矩阵替换 |
| **C** | Windows 桌面/Office/注册表强绑定，Linux 不可用或无对应实现 |
| **D** | 云端服务原子（讯飞开放平台/Dify 等），跨平台但需网络与 API 凭证 |
| **?** | 未逐一核实 |

## 3. 组件级分级（静态扫描数据）

| 组件 | py 文件数 | win32 分支 | pywin32 导入 | pynput | pyautogui | 级 | 说明 |
|------|---:|---:|---:|---:|---:|---|---|
| astronverse-dataprocess | 9 | 0 | 0 | 0 | 0 | A | 变量/表达式/字符串等数据处理 |
| astronverse-datatable | 5 | 0 | 0 | 0 | 0 | A | 内存表处理 |
| astronverse-email | 5 | 0 | 0 | 0 | 0 | A | SMTP/IMAP（Python 库） |
| astronverse-encrypt | 4 | 0 | 0 | 0 | 0 | A | base64/md5/sha/对称加解密 |
| astronverse-enterprise | 3 | 0 | 0 | 0 | 0 | A | 共享文件夹/共享变量（路径随平台） |
| astronverse-network | 7 | 0 | 0 | 0 | 0 | A | HTTP/FTP 请求 |
| astronverse-report | 2 | 0 | 0 | 0 | 0 | A | 日志打印 |
| astronverse-script | 4 | 0 | 0 | 0 | 0 | A | `Script.module`/`Script.process`：importlib 扩展入口 |
| astronverse-smart | 6 | 0 | 0 | 0 | 0 | A | `Smart.run_code` 动态代码（按运行时环境）* |
| astronverse-database | 6 | 1 | 0 | 0 | 0 | A | 源码含 `elif Linux` 双分支；数据库驱动自备 |
| astronverse-pdf | 6 | 1 | 0 | 0 | 0 | A* | 有 Linux 分支；PDF 转图片依赖外部二进制（如 poppler） |
| astronverse-ai | 20 | 1 | 0 | 1 | 0 | D | Dify/星火 Agent 等云调用（HTTP）；chat 辅助定位用 pynput.mouse |
| astronverse-openapi | 5 | 0 | 0 | 0 | 0 | D | `common_ocr`、票据/证照识别等讯飞开放平台 API |
| astronverse-system | 17 | 6 | 4 | 0 | 5 | B | 有 Linux 核心：`run_command`/进程/剪贴板/文件；**`screen_shot` Linux 走 `scrot -z`（X11）**；`screen_lock/unlock` 等部分为 Windows 路径 |
| astronverse-input | 12 | 3 | 22 | 2 | 41 | B | `Gui.*`：Windows API 为主，**Linux 回退 pynput（X11）** |
| astronverse-dialog | 4 | 0 | 0 | 2 | 0 | B | 对话框自动化用 pynput.mouse（X11） |
| astronverse-vision | 6 | 0 | 0 | 0 | 9 | B | **匹配核心 OpenCV+Pillow+NumPy 跨平台**；取图入口经 pyautogui；给图即可在 Linux 用 |
| astronverse-verifycode | 4 | 0 | 0 | 0 | 14 | B | 验证码点击/滑块，取图与坐标依赖 pyautogui（X11） |
| astronverse-cua | 4 | 0 | 0 | 0 | 83 | B | `ComputerUse.run`：pyautogui 计算机使用（X11） |
| astronverse-software | 7 | 2 | 22 | 0 | 0 | B/C | 源码含 Linux 分支：`Software.cmd`/打开命令类可用；注册表（core_win/registry_windows）与 Windows 程序管理为 C |
| astronverse-browser | 11 | 1 | 31 | 0 | 2 | B* | 浏览器自动化主体走 CDP/浏览器插件（协议层跨平台）；win32 标记集中在窗口绑定逻辑，需真机验证 |
| astronverse-excel | 9 | 2 | 7 | 0 | 0 | C* | 深依赖 Windows Excel/WPS COM 自动化；Linux 无等价桌面路径（表格数据处理可用 datatable 替代） |
| astronverse-word | 7 | 1 | 2 | 0 | 0 | C* | 桌面 Word 自动化路径为主；文档级处理建议改文件格式库 |
| astronverse-window | 7 | 2 | 29 | 0 | 0 | C | `Window.*` 窗口管理，win32 句柄 API |
| astronverse-winelement | 5 | 0 | 0 | 0 | 11 | C* | `WinEle.*` Windows UIA 元素树；Linux 无障碍树需另走 AT-SPI |

（计数为静态标记出现次数，仅供相对比较，不等于调用点数量。）

## 4. 关键原子在 openKylin Wayland 的落地结论

| 需求 | 首选原子 | Linux/Wayland 结论 |
|------|----------|--------------------|
| 执行 shell 命令（loginctl/grim/wtype/ydotool…） | `System.run_command` / `System.cmd` | 可用（subprocess，Linux 核心存在） |
| 加载自定义 Python 模块 | `Script.module`（模块需 `main(**kwargs)`） | 可用（importlib，纯 Python） |
| 模板找图/存在判断 | `CV.is_image_exist` / `CV.wait_image` / `CV.cv_click` | 匹配可用（OpenCV）；**截图源换成 grim**（System.screen_shot 的 scrot 在 Wayland 失败） |
| OCR | `OpenApi.common_ocr` | 云 API（需凭证）；离线 OCR 需自建 |
| 全屏截图 | `System.screen_shot` | X11 可用；Wayland 不可用（scrot）→ 经 `System.run_command` 调 grim |
| 键盘/鼠标 | `Gui.keyboard` / `Gui.mouse` 等 | X11 可用（pynput）；纯 Wayland 不可用 → wtype/ydotool（run_command），且先做会话门禁 |
| 窗口/控件树 | `Window.*` / `WinEle.*` | Windows 专属；Linux 上窗口信息走 wmctrl/AT-SPI 等外部通道 |
| Office 文档 | `Excel.*` / `Docx.*` | Windows 桌面自动化路径；Linux 改用文件格式库或浏览器/在线方案 |
| 浏览器自动化 | `Browser*` 族 | 协议层具备跨平台基础，窗口绑定部分待真机验证 |
| 变量/加解密/HTTP/邮件/PDF/数据库 | 各 A/D 级组件 | 直接可用（外部依赖与密钥自备） |

## 5. openKylin Wayland 无人值守推荐技术栈

1. 流程前置：`linux-capture-injection-probe`（选通道）+
   `linux-session-health-check`（门禁/恢复）；
2. 系统操作：`System.run_command` 调本机命令；自定义逻辑收敛为
   `main(**kwargs)` 模块经 `Script.module` 加载；
3. 感知：grim 抓帧 → 多模态 Agent 判读（首选）或 `CV.is_image_exist`；
4. 注入：wlcom（wlroots）优先 wtype；跨合成器/鼠标用 ydotool（uinput 权限
   + ydotoold）；会话失活恢复后重开注入句柄；
5. 回读：`linux-ui-visual-verify` 证据化断言；
6. 避开 C 级原子，A/D 级原子正常用，B 级按本表替换通道。

## 6. 待真机动态验证清单（建议提 PR/参赛演示前完成）

- [ ] openKylin 2.0（wlcom）下 grim 实抓、锁屏期 grim 行为
- [ ] `System.run_command`、`Script.module` 在 engine 内端到端调用本套件脚本
- [ ] `CV.is_image_exist` 对 grim PNG 的匹配结果
- [ ] wtype 在 wlcom 的键盘输入；ydotool + uinput 权限配置
- [ ] X11 会话下 pynput/scrot 原路径与本套件替换路径对照
- [ ] amd64 以外架构（ARM64/RISC-V/LoongArch）的 engine 依赖可用性
