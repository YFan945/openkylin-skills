# 实现对照

本文件描述启用管理器的桌面小插件的典型实现模式。这些模式已在 `peony-extensions` 中的若干官方 widget 上验证过，但**不要求这些项目存在于当前环境**。

- 如果当前环境中存在 `peony-extensions` 仓库，可把下列 widget 作为活的对照参考。
- 如果不存在，直接依据本文件、[templates.md](templates.md) 和 [external-projects.md](external-projects.md) 描述的模式实现即可，无需依赖任何外部项目。

## 可选的对照参考项目

若 `peony-extensions` 可用，下列目录（相对仓库根目录）是有用的对照样例：

- `peony-extensions/org.ukui.desktop-clock-widget`
- `peony-extensions/org.ukui.desktop-image-widget`

存在这些项目时，建议按下面顺序阅读：

1. `metadata.json`
2. `.pro`
3. `ui/main.qml`
4. `*-widget-context-menu.qml`
5. `ui/preview/*.qml`

## 三种参考模式

将下面三类描述视为模式范型，无论对应项目是否在本地存在都适用。

### 复杂模式（时钟型）

新 widget 具备以下特征时，参考“时钟型”模式：

- 变体判断逻辑复杂
- 预览中包含较多动画行为
- 需要额外的同包 QML 辅助组件
- 需要把字体或数据文件一起安装到 widget 目录
- 需要带实例配置的 C++ 后端

时钟型模式的关键实现要点：

- 用几何尺寸 + 存储配置 + 预览变体三者推导生效变体（见 [templates.md](templates.md) 的“尺寸变体选择”）
- 同包辅助 QML（例如表盘绘制组件）必须随 widget 一起安装
- 若使用字体或数据文件（如 `.ttf`、字典文件），同样要安装到 widget 目录或资源包中
- C++ 后端拆分为 `plugin.cpp` + `<name>backend.cpp`（如需，可再拆分功能源文件）

### 简单模式（图片型）

新 widget 具备以下特征时，参考“图片型”模式：

- 尺寸变体逻辑较简单
- 只需要固定的小/中/大三档
- 后端较轻，不依赖额外的辅助 QML

图片型模式的关键实现要点：

- 变体仅依据几何尺寸或配置判断（见 [templates.md](templates.md) 的简化逻辑）
- 后端为 `plugin.cpp` + `<name>backend.cpp`
- 预览图标等静态资源放入资源包

## 典型安装事实

下列事实来自官方 widget 的安装规则，可作为安装布局的参考基线：

- 启用管理器的 widget 安装到 `/usr/share/ukui/widgets/<Id>/` 的**扁平**目录中
- 时钟型 widget 通常安装：`main.qml`、`*-widget-context-menu.qml`、`small.qml`、`medium.qml`、`large.qml`，以及辅助 QML（如表盘组件）和字体文件
- 图片型 widget 通常安装标准 5 个 QML 文件，并把图标等资源放入资源包
- 在 `peony-extensions` 仓库内，这些 widget 都使用 `qmake`；第三方独立项目可用 `qmake` 或 `CMake`，只要安装结果一致即可

## 仓库集成（仅 peony-extensions 内开发时）

仅当在 `peony-extensions` 仓库内创建新 widget 时，才需要把目录名加入 `peony-extensions.pro` 的 `SUBDIRS`。第三方独立项目无此步骤。

目录命名遵循现有模式：

- `org.ukui.<new-name>-widget`

## 仓库内模式与第三方模式的区别

`peony-extensions` 仓库内模式：

- 可参考现有插件目录结构（若存在）
- 默认使用 `qmake`
- 默认复用 `common.pri`
- 需要修改 `peony-extensions.pro`

第三方独立项目模式：

- 参考插件的安装结果和运行契约，而不是机械复制仓库结构
- 构建系统可能是 `qmake`，也可能是 `CMake`
- 不应假定存在 `common.pri`
- 重点是补齐独立安装与部署规则

如果用户目标是第三方项目，除本文件外，还要继续读取 [external-projects.md](external-projects.md)。

## 右键菜单实现要点

参考 [templates.md](templates.md) 中的菜单骨架：

- `openAt(x, y)` 调用 `ctxMenu.popup(host, x, y)`，不要把 `Popup` 放在 `Loader` 里用 `x/y + open()`
- `main.qml` 中 `MouseArea` 放在文件末尾，`z: 100000`
- 提供 `canRemoveFromDesktop`（预览模式或 `resolvedInstanceId < 0` 时禁用移除）

## 验证清单

- widget 能出现在管理器列表中
- 管理器能显示小、中、大三档预览
- 从管理器添加到桌面成功
- 从管理器拖放到桌面成功
- 右键动作只在真实桌面实例中生效
- 右键菜单可见且项可点击（更多插件、尺寸切换、移除）
- 尺寸切换会检查可用空间，并在切换后钳制位置
