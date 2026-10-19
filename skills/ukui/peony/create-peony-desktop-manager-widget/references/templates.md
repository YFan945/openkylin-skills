# 模板参考

创建或更新需要出现在桌面小插件管理器中的 widget 时，使用本文件中的模板和约束。

## metadata.json

```json
{
  "Authors": [{ "Name": "<author>", "Email": "<email>" }],
  "Id": "org.ukui.<name>-widget",
  "Icon": "<icon-name>",
  "Name": "<english name>",
  "Name[zh_CN]": "<chinese name>",
  "Tooltip": "<english tooltip>",
  "Tooltip[zh_CN]": "<chinese tooltip>",
  "Description": "<english description>",
  "Description[zh_CN]": "<chinese description>",
  "Version": "1.0",
  "Website": "https://ukui.org",
  "BugReport": "https://gitee.com/openkylin/peony/issues",
  "ShowIn": "Desktop",
  "Contents": {
    "Main": "main.qml",
    "Layer": 1,
    "Dragable": true,
    "Resizable": false,
    "SizePolicy": 1,
    "DoDecoration": true,
    "DoBlur": true,
    "ShowInManager": true,
    "SizeHint": [4, 2],
    "GridUnitSize": 76,
    "ManagerVariants": [
      {
        "id": "small",
        "name": "<name> (Small)",
        "description": "<description>",
        "sizeHint": [2, 2],
        "previewSize": [96, 96],
        "desktopSize": [136, 136],
        "previewMain": "small.qml",
        "fixedResizable": false
      },
      {
        "id": "medium",
        "name": "<name> (Medium)",
        "description": "<description>",
        "sizeHint": [4, 2],
        "previewSize": [209, 96],
        "desktopSize": [296, 136],
        "previewMain": "medium.qml",
        "fixedResizable": false
      },
      {
        "id": "large",
        "name": "<name> (Large)",
        "description": "<description>",
        "sizeHint": [4, 4],
        "previewSize": [209, 209],
        "desktopSize": [296, 296],
        "previewMain": "large.qml",
        "fixedResizable": false
      }
    ]
  }
}
```

以下要点需要与现有 widget 保持一致：

- `ShowInManager` 必须为 `true`，否则不会出现在管理器列表中。
- `GridUnitSize` 固定为 `76`。
- `SizePolicy` 为 `1`，表示按网格尺寸布局。
- `previewMain` 必须是扁平文件名。
- `desktopSize` 需要和 QML 中尺寸切换使用的像素值保持一致。

## peony-extensions 的 qmake 布局

启用管理器的小插件可使用 `qmake`，在 `peony-extensions` 仓库内时通过 `include(../common.pri)` 复用公共配置；第三方独立项目则不依赖 `common.pri`，需显式补齐配置。

```qmake
QT += quick widgets
TEMPLATE = lib
CONFIG += plugin

TARGET = <backend-name>

include(../common.pri)

SOURCES += src/plugin.cpp src/<name>backend.cpp
HEADERS += src/plugin.h src/<name>backend.h
# RESOURCES += res/<name>.qrc

qmldir.files += qmldir
qmldir.path  = $$[QT_INSTALL_QML]/org/ukui/<module-name>
target.path  = $$[QT_INSTALL_QML]/org/ukui/<module-name>

widget.files += \
    metadata.json \
    ui/<name>-widget-context-menu.qml \
    ui/main.qml \
    ui/preview/small.qml \
    ui/preview/medium.qml \
    ui/preview/large.qml

widget.path = /usr/share/ukui/widgets/org.ukui.<name>-widget
INSTALLS += target qmldir widget
```

把所有运行时会被 QML 用到的额外文件都加入安装：

- 通过 `import "."` 或 `Loader` 加载的辅助 QML
- 需要安装到 widget 目录下的字体
- 依赖扁平安装树的预览资源文件

例如时钟型 widget 除标准文件外，往往还会额外安装：

- `ui/AnalogClockFace.qml`（同包辅助 QML）
- `fonts/<font>.ttf`（widget 目录下的字体）

## qmldir 约束

保持 `TARGET`、`qmldir` 和 `plugin.cpp` 中注册的模块信息完全一致。

```plain
module org.ukui.desktopclock
plugin desktopclockbackend
```

如果 `plugin.cpp` 中断言或注册的 URI 与 `qmldir` 不一致，先修正命名，再继续后续工作。

## main.qml 结构

顶层使用 `WidgetItem`。

至少覆盖这些职责：

- 从 `widgetPreviewMode` 判断是否处于管理器预览模式
- 从 `widgetPreviewVariantId` 获取当前预览变体
- 解析桌面 shell 对象，用于删除实例、打开管理器和尺寸检查
- 根据预览模式、存储配置和当前几何尺寸推导生效变体
- 为右键菜单提供 `Loader`
- 在预览模式下禁用右键交互

右键菜单采用延迟加载模式：

```qml
Loader {
    id: ctxMenuLoader
    width: 0
    height: 0
    active: false
    asynchronous: false
    source: Qt.resolvedUrl("<name>-widget-context-menu.qml")
    onLoaded: {
        item.host = root
    }
}
```

不要在 `main.qml` 顶层直接提前构造菜单弹窗。

`*-widget-context-menu.qml` 内使用 `Menu` + `Menu.popup(host, x, y)`，不要用 `Popup { ... open() }` 直接定位。菜单挂在 0×0 的 `Loader` 里时，裸 `Popup.open()` 往往无法正确显示；`Menu.popup` 会以 `host`（`WidgetItem` 根）为锚点弹出到桌面 overlay。

```qml
// *-widget-context-menu.qml
function openAt(x, y) {
    if (!host)
        return
    ctxMenu.popup(host, x, y)
}

Menu {
    id: ctxMenu
    // MenuItem ...
}
```

`main.qml` 末尾放置捕获右键的 `MouseArea`，`z: 100000`，`acceptedButtons: Qt.RightButton`，避免被 `ColumnLayout` / `Canvas` 等内容层挡住。

## 尺寸变体选择

对于复杂 UI 或动画较多的 widget，优先复用时钟插件的变体判断逻辑：

```qml
readonly property string resolvedVariant: variantFromGeometry.length > 0 ? variantFromGeometry
    : (variantFromConfig.length > 0 ? variantFromConfig : "")
readonly property string autoMode: variantFromGeometry.length > 0 ? variantFromGeometry
    : (shortSide >= 180 ? "large" : (shortSide >= 96 ? "medium" : "small"))
readonly property string sizeMode: (previewMode && previewVariantId.length > 0) ? previewVariantId
    : (resolvedVariant.length > 0 ? resolvedVariant : autoMode)
```

只有在界面简单、仅依赖几何尺寸和配置即可判断时，才使用图片插件的简化逻辑：

```qml
readonly property string sizeMode: variantFromGeometry.length > 0 ? variantFromGeometry : variantFromConfig
```

常用的几何阈值参考为：

- `w <= 180 && h <= 180` -> `small`
- `w >= 260 && h <= 180` -> `medium`
- `w >= 260 && h >= 260` -> `large`

## 预览 QML

对于 `ui/preview/{small,medium,large}.qml`：

- 顶层使用 `Item`，不要使用 `WidgetItem`
- `width` 和 `height` 对应 metadata 中的 `previewSize`
- 使用 `widgetPreviewMode` 判断是否处于管理器预览
- 避免在管理器预览壳里启用动画遮罩或较重的动态效果

如果设计中使用 `OpacityMask`，用 `Loader` 包裹，仅在非管理器预览时激活，保证管理器中的预览稳定静态。

## 桌面 shell API

QML 侧通常会依赖这些桌面 shell API：

- `removeWidgetInstance(instanceId)`
- `showWidgetManager()`
- `canResizeWidgetTo(self, ref, w, h)`
- `clampWidgetPositionToScreen(item, w, h)`
- `getScreenAvailableGeometry(item)`

切换尺寸时，resize 检查的两个对象参数都传 widget 根对象。

## 常见故障

- widget 不出现在管理器中：缺少 `ShowInManager: true`
- 添加或拖放失败：在 `main.qml` 中过早创建了菜单弹窗
- 预览文件加载失败：metadata 里写成了 `ui/...` 或 `preview/...` 路径
- 菜单打开后为空：菜单 QML 没有加入 `widget.files`
- 右键无反应或菜单不可见：用了 `Popup.open()` 而非 `Menu.popup(host, x, y)`；或 `MouseArea` 的 `z` 过低、未放在 `main.qml` 末尾
- 运行时报辅助组件缺失：同包 QML 没有安装
- URI 加载失败：`TARGET`、`qmldir` 与插件注册的模块名不一致
