---
name: create-peony-desktop-manager-widget
description: 创建或更新集成桌面小插件管理器的 peony-qt-desktop 小插件，包括 `ShowInManager`、`ManagerVariants`、小/中/大三档预览 QML，以及启用管理器的 widget 所用的 qmake/CMake 安装布局。当需要为 `peony-extensions` 或第三方独立项目生成、修改能在管理器中展示、支持固定尺寸变体，或遵循 `WidgetItem` + 延迟加载右键菜单 + 管理器预览壳模式的桌面小插件时使用。本 skill 自包含所需模式，不依赖任何现有 widget 项目存在。生成新插件前必须先询问缺失的关键信息；若为外部项目生成构建文件且用户未说明构建系统，先确认使用 qmake 还是 CMake。
---

# create-peony-desktop-manager-widget

在通用 `create-peony-widget` 模式之上，使用本 skill 构建可被桌面小插件管理器识别和展示的小插件。既支持 `peony-extensions` 仓库内开发，也支持第三方独立项目开发。

## 场景判断

- 如果目标项目就在 `peony-extensions` 仓库中，默认采用仓库内插件模式：目录加入 `SUBDIRS`，构建系统优先使用 `qmake`，并复用 `common.pri`。
- 如果目标项目是第三方独立工程，默认采用独立项目模式：先确认构建系统、安装前缀、QML 模块安装路径，以及 widget 文件安装路径。
- 项目场景优先从当前工作目录、已有构建文件、用户给出的目标路径判断；只有无法判断是在 `peony-extensions` 内开发还是第三方独立项目开发时，才向用户确认。

## 需求收集

生成新插件前，必须先检查用户是否已经给出足够信息。缺少关键信息时，先询问用户，不要直接用猜测值生成插件。

至少确认以下信息：

- 插件 Id：反向域名形式，例如 `org.ukui.desktop-weather-widget`。
- 插件显示名称、中文名称、功能描述和图标名。
- 插件功能类型：纯展示、交互控制、系统数据读取、图片/文件展示、网络数据等。
- 是否需要 C++ QML 后端；如果需要，确认 QML module URI、后端类职责和需要访问的系统能力。
- 管理器三档变体的小/中/大尺寸使用固定规格，不询问用户自定义尺寸；只需确认三档分别展示什么内容，以及默认使用哪一档。
- 桌面行为：是否需要右键菜单、设置项、刷新、切换等动作。管理器型 widget 默认可拖拽、不可自由缩放，尺寸切换走固定三档变体，不把拖拽/缩放作为常规必问题。
- 视觉和资源要求：主题适配、背景/圆角/透明度、图标或图片资源、是否需要多语言。
- 构建系统：仓库内 `peony-extensions` 默认 `qmake`；第三方独立项目必须确认 `qmake` 或 `CMake`。
- 第三方独立项目还必须确认安装前缀、Qt QML 模块安装路径、是否允许安装到 `/usr/share/ukui/widgets/`，以及是否需要打包。

如果用户只给出插件名称或一句功能描述，可以先提出一组精简问题收集上述关键信息；不要询问已有固定规范的问题（如三档尺寸大小、管理器使用场景）。只有对无风险的样板字段（如版本号 `1.0`、官网等）才允许使用明确说明的默认值。

## 工作流程

- 先完成“需求收集”。关键信息缺失时先询问用户；信息完整后再生成或修改文件。
- 先从当前环境判断项目场景：`peony-extensions` 内开发，还是第三方独立项目开发；无法判断时再询问用户。
- 修改构建文件前先确认构建系统。仓库内 `peony-extensions` 默认使用 `qmake`；第三方独立项目若用户未说明，先确认是 `qmake` 还是 `CMake`。
- 在 `metadata.json` 中补齐管理器契约：设置 `ShowInManager`、定义 `ManagerVariants`，并保证 `Main` 与各个 `previewMain` 都使用扁平文件名。
- 保持 `/usr/share/ukui/widgets/<Id>/` 下的扁平安装布局。凡是通过 `Loader`、`import "."` 或 metadata 引用到的 QML 文件都必须安装。
- 在 `ui/main.qml` 中用顶层 `WidgetItem` 承载管理器实例逻辑。右键菜单通过 `Loader` 延迟创建；`main.qml` 里不要直接放 `Menu`/`Popup`，菜单 QML 内用 `Menu.popup(host, x, y)`。
- 提供 `ui/preview/small.qml`、`medium.qml`、`large.qml`，并将管理器预览模式与真实桌面实例模式分开处理。
- 如果小插件位于 `peony-extensions` 仓库内，创建目录后同步把子目录加入 `peony-extensions.pro`。
- 如果小插件位于第三方独立项目中，补齐独立项目的安装规则，确保 QML 插件和 widget 元数据最终仍安装到 peony 可发现的位置。
- 验证管理器列表展示、添加到桌面、拖放、尺寸切换和右键动作。

## 第三方独立项目额外要求

- 明确安装前缀，避免只生成源码而没有可部署路径。
- 明确 QML 模块安装路径，例如 `$$[QT_INSTALL_QML]/org/ukui/<module>` 或 CMake 对应的 Qt QML 安装目录。
- 明确 widget 元数据安装路径：`/usr/share/ukui/widgets/<Id>/`。
- 若独立项目不复用 `peony-extensions/common.pri`，需要显式补齐 Qt 模块、plugin 配置、安装规则和必要依赖。
- 若使用 CMake，需要显式生成与 `qmake` 版本等价的安装结果，而不是只完成编译目标。

## 必须遵守的约束

- 安装后的 widget 文件必须扁平化。`metadata.json` 中只能写 `main.qml`、`small.qml`、`medium.qml`、`large.qml`，不能写 `ui/...` 目录路径。
- 同包 QML 依赖必须全部安装。例如表盘类辅助组件（`AnalogClockFace.qml` 之类）必须加入安装列表。
- 优先沿用现有右键菜单模式：独立的 `*-widget-context-menu.qml` 文件，加上 `main.qml` 中 `Loader { active: false }` 延迟加载；菜单 QML 内用 `Menu` + `Menu.popup(host, x, y)`，禁止在延迟加载文件里用裸 `Popup.open()`；`main.qml` 末尾用 `z: 100000` 的 `MouseArea` 捕获右键。
- 明确区分预览模式。不要让带动画的 `OpacityMask` 内容在管理器预览壳里长期处于激活状态。
- 尺寸切换必须按桌面 shell API 的用法处理：先做 resize 检查，再在修改尺寸后钳制位置（API 列表见 [references/templates.md](references/templates.md) 的“桌面 shell API”）。
- 需要自由缩放且不进入管理器的 widget，属于“系统监视器型”模式：支持缩放，但不使用 `ShowInManager` 和 `ManagerVariants`。
- 第三方独立项目必须保证最终安装产物与 peony 运行时发现逻辑兼容，不能只在工程目录中保留源码结构。

## 按需读取的参考资料

- 字段模板、安装布局和 QML 骨架见 [references/templates.md](references/templates.md)。
- 启用管理器的实现模式（时钟型 / 图片型 / 系统监视器型），以及新插件应优先参考哪种模式，见 [references/implementations.md](references/implementations.md)。这些模式不依赖任何外部项目存在。
- 第三方独立项目的构建、安装和交付建议见 [references/external-projects.md](references/external-projects.md)。

## 校验

- 如果环境中存在 skill-creator 校验脚本（`skill-creator/scripts/quick_validate.py`），修改后用它校验本 skill 目录。
- `agents/openai.yaml` 发生变更或缺失时，保持其与本 skill 的内容一致。
