---
name: peony-preview-page-plugin
description: >-
  Implements Peony preview page plugins using PreviewPagePluginIface and
  PreviewPageIface, modeled after DefaultPreviewPageFactory. Use when adding a
  right-side preview panel plugin, custom file preview behavior, or a new
  preview factory .so for Peony.
  Before generating or editing build files, ask whether the project uses CMake
  or qmake unless the user already stated it.
---

# Peony 预览插件（PreviewPagePluginIface）Skill

## 工作流：先确认构建系统（询问式）

**在生成或修改 `CMakeLists.txt`、`.pro`，或给出具体编译命令之前，须先向用户确认：**

1. 该插件工程计划用 **CMake** 还是 **qmake（.pro）** 构建？
2. 若用户已明确说明，则**无需重复追问**。
3. 若未说明：**先提问二选一**，不要默认假设。

**选择建议**：**qmake** 与 `peony-extensions` / `common.pri` 一致；**CMake** 用 **`pkg-config peony`**，安装目录用 **`PEONY_EXTENSIONS_INSTALL_DIR`**（与 Peony 右键菜单 skill 一致）。

下文接口与生命周期与构建无关；**构建、安装**按 **A. qmake** / **B. CMake** 执行。

## 适用场景

当你要新增 Peony 右侧预览面板插件时使用本 skill，例如：
- 新增“文本/图片/PDF/Office”自定义预览页
- 替换或扩展默认 `Default Preview`
- 在外部插件（`.so`）中提供新的预览工厂

参考实现：
- 默认工厂：`libpeony-qt/controls/preview-page/default-preview-page/default-preview-page-factory.*`
- 默认预览页：`libpeony-qt/controls/preview-page/default-preview-page/default-preview-page.*`
- 插件示例：`peony-qt-plugin-test/peony-qt-preview-file-content-plugin/content-preview-page-factory.*`

## 核心接口与职责

接口定义：`plugin-iface/preview-page-plugin-iface.h`

你必须实现两层：

1. **工厂层**：`Peony::PreviewPagePluginIface`（插件入口）
2. **页面层**：`Peony::PreviewPageIface`（真正展示 UI 的页面对象）

### 1) 工厂层必须实现

- `pluginType()`：返回 `PluginInterface::PreviewPagePlugin`
- `name()` / `description()` / `icon()`（返回类型以 **`plugin-iface.h`** 为准）
- `setEnable(bool)` / `isEnable()`
- `createPreviewPage()`

并且类声明必须包含：
- `Q_PLUGIN_METADATA(IID PreviewPagePluginIface_iid FILE "common.json")`（若使用版本检查，须带 `FILE` 与 `common.json`）
- `Q_INTERFACES(Peony::PreviewPagePluginIface)`

### 2) 页面层必须实现

`PreviewPageIface` 的 5 个方法：
- `prepare(const QString &uri, PreviewType type)`
- `prepare(const QString &uri)`
- `startPreview()`
- `cancel()`
- `closePreviewPage()`

> 推荐让页面类继承 `QWidget`（或 `QStackedWidget`）+ `PreviewPageIface`，类似 `DefaultPreviewPage`。

## 推荐实现骨架

### 工厂骨架

```cpp
#include <QObject>
#include <peony-qt/preview-page-plugin-iface.h>

class MyPreviewPageFactory : public QObject, public Peony::PreviewPagePluginIface
{
    Q_OBJECT
    Q_PLUGIN_METADATA(IID PreviewPagePluginIface_iid FILE "common.json")
    Q_INTERFACES(Peony::PreviewPagePluginIface)
public:
    explicit MyPreviewPageFactory(QObject *parent = nullptr) : QObject(parent) {}
    ~MyPreviewPageFactory() override = default;

    PluginType pluginType() override { return PluginType::PreviewPagePlugin; }
    const QString name() override { return tr("My Preview"); }
    const QString description() override { return tr("Custom preview page for Peony"); }
    const QIcon icon() override { return QIcon::fromTheme("ukui-preview-file-symbolic"); }
    void setEnable(bool enable) override { m_enable = enable; }
    bool isEnable() override { return m_enable; }

    Peony::PreviewPageIface *createPreviewPage() override;

private:
    bool m_enable = true;
};
```

### 页面骨架

```cpp
#include <QStackedWidget>
#include <peony-qt/preview-page-plugin-iface.h>

class MyPreviewPage : public QStackedWidget, public Peony::PreviewPageIface
{
    Q_OBJECT
public:
    explicit MyPreviewPage(QWidget *parent = nullptr);
    ~MyPreviewPage() override;

    void prepare(const QString &uri, PreviewType type) override;
    void prepare(const QString &uri) override;
    void startPreview() override;
    void cancel() override;
    void closePreviewPage() override;

private:
    QString m_uri;
    PreviewType m_type = PreviewType::Other;
};
```

## 行为建议（按 DefaultPreviewPageFactory 习惯）

- `createPreviewPage()` 每次返回新页面对象（不要复用已销毁对象）
- `prepare(...)` 只做“数据准备”，避免重活阻塞 UI
- `startPreview()` 执行真正展示/加载逻辑（可异步）
- `cancel()` 需要可重入，保证频繁切换选中时不崩溃
- `closePreviewPage()` 释放 watcher/任务/缓存绑定

## 注册与加载链路

无需手动写注册代码到主程序。只要插件被扫描到，`PluginManager` 会自动注册：
- `libpeony-qt/plugin-manager.cpp` 中 `PluginType::PreviewPagePlugin`
- 调用 `PreviewPageFactoryManager::registerFactory(previewPageFactory->name(), previewPageFactory);`

默认内置工厂由 `PreviewPageFactoryManager` 在初始化时注册：
- `DefaultPreviewPageFactory::getInstance()`

这意味着你的外部插件与默认工厂会一起出现在可选预览工厂列表中（按名称区分）。

## 构建、安装与验证

### 扩展目录（qmake 与 CMake 通用）

```bash
EXT_DIR="$(pkg-config --variable=libdir peony)/peony-extensions"
```

**CMake** 安装须使用 **`PEONY_EXTENSIONS_INSTALL_DIR`**（由 **`pkg-config --variable=libdir peony`** 推导），勿仅用 **`${CMAKE_INSTALL_LIBDIR}/peony-extensions`**（与 Peony 右键菜单 skill 一致）。

---

### A. qmake 外部插件模板（支持独立目录开发）

```qmake
QT += core gui widgets

include($$PWD/common.pri)

TARGET = peony-my-preview-page-plugin
TEMPLATE = lib

PKGCONFIG += peony
CONFIG += link_pkgconfig no_keywords c++11 plugin debug

SOURCES += \
    my-preview-page-factory.cpp \
    my-preview-page.cpp

HEADERS += \
    my-preview-page-factory.h \
    my-preview-page.h

DISTFILES += $$PWD/common.json

commonjson.path = $$[QT_INSTALL_LIBS]/peony-extensions
commonjson.files = $$PWD/common.json
INSTALLS += commonjson

target.path = $$[QT_INSTALL_LIBS]/peony-extensions
INSTALLS += target
```

---

### B. CMake 构建

```cmake
cmake_minimum_required(VERSION 3.16)
project(peony_my_preview_page_plugin LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_AUTOMOC ON)

find_package(PkgConfig REQUIRED)
pkg_check_modules(PEONY REQUIRED IMPORTED_TARGET peony)

execute_process(
    COMMAND ${PKG_CONFIG_EXECUTABLE} --variable=libdir peony
    OUTPUT_VARIABLE _PEONY_PC_LIBDIR
    OUTPUT_STRIP_TRAILING_WHITESPACE
    RESULT_VARIABLE _PEONY_PC_LIBDIR_RES
)

include(GNUInstallDirs)
if(_PEONY_PC_LIBDIR_RES EQUAL 0 AND _PEONY_PC_LIBDIR)
    set(_PEONY_EXT_DEFAULT "${_PEONY_PC_LIBDIR}/peony-extensions")
else()
    set(_PEONY_EXT_DEFAULT "${CMAKE_INSTALL_FULL_LIBDIR}/peony-extensions")
endif()

set(PEONY_EXTENSIONS_INSTALL_DIR "${_PEONY_EXT_DEFAULT}" CACHE PATH
    "Peony 扩展安装目录（默认与 pkg-config peony 的 libdir/peony-extensions 一致）")

find_package(Qt5 REQUIRED COMPONENTS Widgets)

add_library(peony-my-preview-page-plugin MODULE
    my-preview-page-factory.cpp
    my-preview-page.cpp
)

target_link_libraries(peony-my-preview-page-plugin PRIVATE
    Qt5::Widgets
    PkgConfig::PEONY
)

set_target_properties(peony-my-preview-page-plugin PROPERTIES
    PREFIX "lib"
    OUTPUT_NAME "peony-my-preview-page-plugin"
)

install(TARGETS peony-my-preview-page-plugin
    LIBRARY DESTINATION "${PEONY_EXTENSIONS_INSTALL_DIR}"
)
install(FILES common.json
    DESTINATION "${PEONY_EXTENSIONS_INSTALL_DIR}"
)
```

**典型命令**：`cmake -S . -B build -DCMAKE_INSTALL_PREFIX=/usr` → `cmake --build build` → `sudo cmake --install build`。

---

## 最小验收清单

1. 插件 `.so` 能被 Peony 扫描到（位于 **`$EXT_DIR`**；**`common.json`** 与 `.so` 同目录）
2. `pluginType()` 确认为 `PreviewPagePlugin`
3. `PreviewPageFactoryManager::getPluginNames()` 中能看到你的 `name()`
4. 选中文件后能够进入 `prepare()` + `startPreview()`
5. 快速切换选中时不会崩溃、卡死、残留旧内容

## 常见坑

1. **IID 写错**：必须是 `PreviewPagePluginIface_iid`
2. **类型返回错**：`pluginType()` 不是 `PreviewPagePlugin`
3. **只实现工厂不实现页面**：`createPreviewPage()` 返回空或非法对象
4. **取消逻辑不完整**：异步任务回调访问已销毁页面
5. **name() 重名**：会导致工厂注册冲突（`registerFactory` 返回 false）
6. **CMake 安装路径错误**：Peony 无法加载 `.so`

## 实施步骤（建议执行顺序）

1. 新建工厂类（先保证能编译、被扫描）
2. 新建最小页面类（先显示静态占位内容）
3. 实现 `prepare/startPreview/cancel` 生命周期
4. 加入真实预览逻辑（按 `PreviewType` 分支）
5. 做快速切换与关闭窗口压力测试

## 自检

- [ ] 已按用户选择使用 **CMake 或 qmake**
- [ ] `.so` 与 **`common.json`** 均在 **`$(pkg-config --variable=libdir peony)/peony-extensions`**
