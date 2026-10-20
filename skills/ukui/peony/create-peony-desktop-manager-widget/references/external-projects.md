# 第三方独立项目参考

当桌面小插件不在 `peony-extensions` 仓库内开发，而是在第三方独立项目中维护时，按本文件处理。

## 目标

第三方项目的核心目标不是“做出类似目录结构”，而是“产出能被 peony 桌面和小插件管理器正确发现、加载和展示的安装结果”。

至少保证下面两类产物可被正确安装：

- QML 插件动态库与 `qmldir`
- widget 元数据和 QML 运行文件

## 必问信息

在生成第三方项目构建文件前，先确认：

- 构建系统是 `qmake` 还是 `CMake`
- 目标安装前缀是什么
- 目标系统上 Qt QML 模块安装路径如何确定
- 是否允许安装到 `/usr/share/ukui/widgets/`
- 是否需要打包成独立 deb/rpm 或其他发行包

如果这些信息缺失，不要假定“只要能编译就行”。

## 第三方项目推荐目录

```text
<project-root>/
├── CMakeLists.txt 或 <name>.pro
├── metadata.json
├── qmldir
├── src/
│   ├── plugin.cpp
│   ├── plugin.h
│   ├── <name>backend.cpp
│   └── <name>backend.h
├── ui/
│   ├── main.qml
│   ├── <name>-widget-context-menu.qml
│   └── preview/
│       ├── small.qml
│       ├── medium.qml
│       └── large.qml
└── res/
```

如果有同包辅助组件、字体或静态资源，也一并纳入安装规则。

## qmake 独立项目要点

- 不依赖 `../common.pri`
- 显式声明 `QT += quick widgets`
- 使用 `TEMPLATE = lib` 与 `CONFIG += plugin`
- 显式设置 `TARGET`
- 显式声明 `qmldir.files`、`qmldir.path`、`target.path`
- 显式声明 `widget.files`、`widget.path`
- 确保 `INSTALLS += target qmldir widget`

关键点是安装结果要和 `peony-extensions` 内部插件一致，而不是项目文件写法一致。

## CMake 独立项目要点

如果第三方项目使用 `CMake`，至少覆盖这些能力：

- 构建 QML 插件动态库
- 安装插件动态库到 Qt QML 模块目录
- 安装 `qmldir` 到对应模块目录
- 安装 `metadata.json`
- 安装 `main.qml`
- 安装管理器预览 QML
- 安装右键菜单 QML
- 安装同包辅助 QML、字体、图标、静态资源

判断 CMake 是否正确，不看它是否“能编译”，而看它是否能安装出与 peony 发现机制兼容的完整结果。

## 安装目标

通常需要安装到以下两类路径：

- QML 模块：`<Qt QML dir>/org/ukui/<module>/`
- widget 目录：`/usr/share/ukui/widgets/<Id>/`

widget 目录下保持扁平安装，例如：

```text
/usr/share/ukui/widgets/org.ukui.example-widget/
├── metadata.json
├── main.qml
├── small.qml
├── medium.qml
├── large.qml
├── example-widget-context-menu.qml
└── 其他运行时文件
```

## 交付检查

在第三方独立项目中，至少检查：

- 编译成功
- 安装规则完整
- 安装后目录结构符合 peony 约定
- 管理器能发现 widget
- 管理器能显示三档预览
- 从管理器添加或拖放到桌面成功
- QML 插件模块可被正常导入

## 常见问题

- 只生成 `.so`，没有安装 `qmldir`
- 安装了 `qmldir`，但 URI 与 `plugin.cpp` 注册模块不一致
- `metadata.json` 中仍引用 `ui/main.qml` 一类源码路径
- CMake 只安装库，没有安装 widget 运行文件
- 把第三方项目当成 `peony-extensions` 子目录来写，结果缺少独立安装逻辑
