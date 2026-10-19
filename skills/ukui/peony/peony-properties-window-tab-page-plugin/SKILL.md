---
name: peony-properties-window-tab-page-plugin
description: >-
  Generates Peony-Qt properties-window tab page plugins by creating a factory
  implementing PropertiesWindowTabPagePluginIface (with tabOrder/supportUris/
  createTabPage/closeFactory) and a PropertiesWindowTabIface page widget, then
  integrates the factory into PropertiesWindowPluginManager registration so it
  loads when opening the properties window. Use when the user asks to add an
  attributes page/tab or mentions BasicPropertiesPageFactory and
  PropertiesWindowTabPagePluginIface.
  When generating build files for an external .so project, ask whether the
  project uses CMake or qmake unless the user already stated it.
---

# Peony 属性页 Tab 插件生成 Skill（支持内置与外部 .so）

## 工作流：模式与构建系统

### 内置 vs 外部 .so

1. **用户说“内置到当前 peony 主仓库”**：走“内置插件模式”（跟随主工程构建，**不涉及**独立 CMake/qmake 二选一）。
2. **用户说“外部 so / 扩展插件 / 参考 peony-share”**：走“外部 .so 模式”。
3. **未明确时先问一句**：要内置还是外部 so（可热插拔）。

### 外部 .so：先确认 CMake 还是 qmake

**在为外部 `.so` 工程生成或修改 `CMakeLists.txt`、`.pro`，或给出具体编译命令之前，须先向用户确认：**

1. 该工程计划用 **CMake** 还是 **qmake（.pro）** 构建？
2. 若用户已明确说明，则**无需重复追问**。
3. 若未说明：**先提问二选一**，不要默认假设。

**选择建议**：**qmake** 与 `peony-extensions` / `common.pri` 一致；**CMake** 用 **`pkg-config peony`**，安装目录使用 **`PEONY_EXTENSIONS_INSTALL_DIR`**（与 Peony 右键菜单 skill 一致）。

## 你将生成什么

1. 一个“工厂/管理类”（factory）：实现 `PropertiesWindowTabPagePluginIface`
2. 一个“Tab 页面控件”：继承 `PropertiesWindowTabIface`（用作 `createTabPage()` 的返回值）
3. 工程集成（两种模式）：
   - **内置模式**：把工厂注册到 `PropertiesWindowPluginManager` 列表，并加入对应 `.pri`
   - **外部 .so 模式**：生成独立插件工程（`TEMPLATE = lib` + `CONFIG += plugin` + `Q_PLUGIN_METADATA`），安装到 `peony-extensions`

> 参考：
> - 内置：`libpeony-qt/controls/property-page/basic-properties-page-factory.*`
> - 外部 .so：`/home/xwj/Project/Project/peony-extensions-v11/peony-extensions/peony-share/app/share-properties-page-plugin.*`

## 关键接口（不要写错签名）

1. `plugin-iface/properties-window-tab-page-plugin-iface.h`
   - 需要实现：
     - `int tabOrder()`
     - `bool supportUris(const QStringList &uris)`
     - `PropertiesWindowTabIface *createTabPage(const QStringList &uris)`
     - `void closeFactory()`
2. `plugin-iface/properties-window-tab-iface.h`
   - `PropertiesWindowTabIface` 继承 `QWidget`，工厂返回它的子类即可

## 生成步骤（内置插件模式，仿 BasicPropertiesPageFactory）

### 第 1 步：创建工厂（YourPropertiesPageFactory）

创建文件（以 `Xxx` 为你的插件前缀）：
- `libpeony-qt/controls/property-page/xxx-properties-page-factory.h`
- `libpeony-qt/controls/property-page/xxx-properties-page-factory.cpp`

对应代码骨架（只需把 `Xxx`、文案和 supported uris 改掉）：

```cpp
// xxx-properties-page-factory.h
#ifndef XXXPROPERTIESPAGEFACTORY_H
#define XXXPROPERTIESPAGEFACTORY_H

#include <QObject>
#include "peony-core_global.h"
#include "properties-window-tab-page-plugin-iface.h"

namespace Peony {
class PropertiesWindowTabIface;
class XxxPropertiesPage;

class PEONYCORESHARED_EXPORT XxxPropertiesPageFactory
    : public QObject, public PropertiesWindowTabPagePluginIface {
    Q_OBJECT
public:
    static XxxPropertiesPageFactory *getInstance();

    // PluginInterface
    const QString name() override { return QObject::tr("Xxx"); }
    PluginType pluginType() override { return PluginType::PropertiesWindowPlugin; }
    const QString description() override { return QObject::tr("Xxx properties page"); }
    const QIcon icon() override { return QIcon::fromTheme("view-paged-symbolic", QIcon::fromTheme("folder")); }
    void setEnable(bool enable) override { Q_UNUSED(enable) }
    bool isEnable() override { return true; }

    // PropertiesWindowTabPagePluginIface
    int tabOrder() override { return 900; } // 数字越小越靠前（按现有实现习惯）
    bool supportUris(const QStringList &uris) override {
        Q_UNUSED(uris)
        return true; // 根据需要过滤 computer/recent/trash/network 等
    }
    PropertiesWindowTabIface *createTabPage(const QStringList &uris) override;
    void closeFactory() override { deleteLater(); }

private:
    explicit XxxPropertiesPageFactory(QObject *parent = nullptr);
    ~XxxPropertiesPageFactory() override;
};
}

#endif
```

```cpp
// xxx-properties-page-factory.cpp
#include "xxx-properties-page-factory.h"
#include "xxx-properties-page.h"

using namespace Peony;

static XxxPropertiesPageFactory *global_instance = nullptr;

XxxPropertiesPageFactory *XxxPropertiesPageFactory::getInstance() {
    if (!global_instance) {
        global_instance = new XxxPropertiesPageFactory;
    }
    return global_instance;
}

XxxPropertiesPageFactory::XxxPropertiesPageFactory(QObject *parent) : QObject(parent) {}
XxxPropertiesPageFactory::~XxxPropertiesPageFactory() = default;

PropertiesWindowTabIface *XxxPropertiesPageFactory::createTabPage(const QStringList &uris) {
    return new XxxPropertiesPage(uris);
}
```

### 第 2 步：创建 Tab 页面（XxxPropertiesPage）

创建文件：
- `libpeony-qt/controls/property-page/xxx-properties-page.h`
- `libpeony-qt/controls/property-page/xxx-properties-page.cpp`

最小可编译骨架：

```cpp
// xxx-properties-page.h
#ifndef XXXPROPERTIESPAGE_H
#define XXXPROPERTIESPAGE_H

#include <QLabel>
#include "properties-window-tab-iface.h"

namespace Peony {

class XxxPropertiesPage : public PropertiesWindowTabIface {
    Q_OBJECT
public:
    explicit XxxPropertiesPage(const QStringList &uris, QWidget *parent = nullptr);
    ~XxxPropertiesPage() override;

    void saveAllChange() override; // 可空：如果没有可编辑字段就留空

private:
    QStringList m_uris;
    QLabel *m_label = nullptr;
};

}

#endif
```

```cpp
// xxx-properties-page.cpp
#include "xxx-properties-page.h"

using namespace Peony;

XxxPropertiesPage::XxxPropertiesPage(const QStringList &uris, QWidget *parent)
    : PropertiesWindowTabIface(parent), m_uris(uris) {
    m_label = new QLabel(tr("Xxx Properties Page\\n\\nuris:\\n%1").arg(m_uris.join(",\\n")), this);
    m_label->setWordWrap(true);
}

XxxPropertiesPage::~XxxPropertiesPage() = default;

void XxxPropertiesPage::saveAllChange() {
    // 如果有编辑数据，在这里保存并触发 thisPageChanged / 或页面内逻辑
}
```

## 第 3 步：把工厂加入 PropertiesWindowPluginManager 的注册列表

需要改 2 个地方（Core 与 stable/ukui3 都有对应实现）：

### Core（libpeony-qt）

1. 在 `libpeony-qt/windows/properties-window.cpp`
   - 添加 include：
     - `#include "xxx-properties-page-factory.h"`
   - 在 `PropertiesWindowPluginManager::PropertiesWindowPluginManager` 构造函数里添加：
     - `registerFactory(XxxPropertiesPageFactory::getInstance());`

2. 在 `libpeony-qt/controls/property-page/property-page.pri`
   - HEADERS 增加 `xxx-properties-page.h`、`xxx-properties-page-factory.h`
   - SOURCES 增加 `xxx-properties-page.cpp`、`xxx-properties-page-factory.cpp`

### stable/ukui3

1. 在 `stable/ukui3/properties-window/properties-window.cpp`
   - 添加 include
   - 在 `PropertiesWindowPluginManager::initFactory()` 或构造处添加 `registerFactory(...)`
2. 在 `stable/ukui3/properties-window/controls/property-page.pri`
   - 同样把 `xxx-*-factory.*` 和 `xxx-*.cpp/.h` 加进 HEADERS/SOURCES

> 验证点：打开属性窗口后，你的 `supportUris()` 返回 `true` 的 URI 集合应当出现一个新的 Tab。

## 生成步骤（外部 .so 插件模式，仿 peony-share）

### 第 1 步：工厂类必须带 Qt 插件元数据

文件建议：
- `your-plugin/app/xxx-properties-page-plugin.h`
- `your-plugin/app/xxx-properties-page-plugin.cpp`
- `your-plugin/app/common.json`

头文件骨架（关键在 `Q_PLUGIN_METADATA` 与 `Q_INTERFACES`）：

```cpp
#include <QObject>
#include <properties-window-tab-page-plugin-iface.h>

class XxxPropertiesPagePlugin : public QObject, public Peony::PropertiesWindowTabPagePluginIface {
    Q_OBJECT
    Q_PLUGIN_METADATA(IID PropertiesWindowTabPagePluginIface_iid FILE "common.json")
    Q_INTERFACES(Peony::PropertiesWindowTabPagePluginIface)
public:
    explicit XxxPropertiesPagePlugin(QObject *parent = nullptr);
    ~XxxPropertiesPagePlugin() override;

    PluginInterface::PluginType pluginType() override { return PluginInterface::PropertiesWindowPlugin; }
    const QString name() override { return tr("Xxx Extension"); }
    const QString description() override { return tr("Xxx properties tab extension"); }
    const QIcon icon() override { return QIcon::fromTheme("view-paged-symbolic"); }
    void setEnable(bool enable) override { m_enable = enable; }
    bool isEnable() override { return m_enable; }

    int tabOrder() override { return 99; }
    bool supportUris(const QStringList &uris) override;
    Peony::PropertiesWindowTabIface *createTabPage(const QStringList &uris) override;
    void closeFactory() override { deleteLater(); }

private:
    bool m_enable = true;
};
```

`common.json` 最小示例：

```json
{
  "pluginName": "XxxPropertiesPagePlugin",
  "version": "11.0.0"
}
```

> 注意：`version` 必须与主程序 `VERSION` 一致，否则 `plugin-manager.cpp` 会跳过加载。

### 第 2 步：页面类仍然用 `PropertiesWindowTabIface`

外部模式与内置模式一致，`createTabPage()` 返回 `PropertiesWindowTabIface*`，不要返回 `QWidget*`。

## 构建、安装与验证（仅外部 .so）

### 扩展目录（qmake 与 CMake 通用）

```bash
EXT_DIR="$(pkg-config --variable=libdir peony)/peony-extensions"
```

**CMake** 须使用 **`PEONY_EXTENSIONS_INSTALL_DIR`**（由 **`pkg-config peony` 的 libdir** 推导），勿仅用 **`${CMAKE_INSTALL_LIBDIR}/peony-extensions`**（与 Peony 右键菜单 skill 一致）。

---

### A. qmake（外部插件）

`app.pro` 关键项（参考 peony-share 的 `app/app.pro`）：

```qmake
QT += core gui widgets
TEMPLATE = lib
CONFIG += plugin c++11 link_pkgconfig
PKGCONFIG += peony

TARGET = peony-xxx
SOURCES += xxx-properties-page-plugin.cpp xxx-page.cpp
HEADERS += xxx-properties-page-plugin.h xxx-page.h

DISTFILES += $$PWD/common.json

target.path = $$[QT_INSTALL_LIBS]/peony-extensions
INSTALLS += target

commonjson.path = $$[QT_INSTALL_LIBS]/peony-extensions
commonjson.files = $$PWD/common.json
INSTALLS += commonjson
```

**命令**：`qmake app.pro` → `make -j$(nproc)` → `sudo make install`。

---

### B. CMake（外部插件）

```cmake
cmake_minimum_required(VERSION 3.16)
project(peony_xxx_properties_plugin LANGUAGES CXX)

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

add_library(peony-xxx MODULE
    xxx-properties-page-plugin.cpp
    xxx-page.cpp
)

target_link_libraries(peony-xxx PRIVATE
    Qt5::Widgets
    PkgConfig::PEONY
)

set_target_properties(peony-xxx PROPERTIES
    PREFIX "lib"
    OUTPUT_NAME "peony-xxx"
)

install(TARGETS peony-xxx
    LIBRARY DESTINATION "${PEONY_EXTENSIONS_INSTALL_DIR}"
)
install(FILES common.json
    DESTINATION "${PEONY_EXTENSIONS_INSTALL_DIR}"
)
```

**典型命令**：`cmake -S . -B build -DCMAKE_INSTALL_PREFIX=/usr` → `cmake --build build` → `sudo cmake --install build`。

---

### 运行时验证（外部 .so）

1. 重启/重新登录 Peony
2. 打开“属性窗口”
3. 对照你的 `supportUris()`：在满足条件的对象上检查你的 tab 是否出现

### 第 4 步：加载链路说明

1. 主程序 `PluginManager` 会扫描扩展目录下 `.so`
2. 识别到 `pluginType() == PropertiesWindowPlugin` 后，调用：
   - `PropertiesWindowFactoryPluginManager::getInstance()->registerFactory(...)`
3. 打开属性窗口时，`PropertiesWindowPluginManager` 遍历工厂并按 `supportUris()` 决定是否显示 tab

> 因此外部模式下**不需要**改 `libpeony-qt/windows/properties-window.cpp` 里的内置注册列表。

## supportUris 的建议写法

参考 `BasicPropertiesPageFactory::supportUris()`：
- 对 `computer:/// recent:/// trash:/// network:///` 这类“非普通文件项”的 uri 默认返回 `false`（避免 UI 不匹配）
- 对 `uris` 数量为 1 或多选的情况按你的页面需求过滤（例如 Permissions 页要求 `uris.count() == 1`）

## 常见坑（必须规避）

1. 旧示例里有 `QWidget *createTabPage(...)` 的写法；当前接口要求 `PropertiesWindowTabIface *`
2. 外部模式若缺少 `Q_PLUGIN_METADATA` 或 `Q_INTERFACES`，插件会编译成功但无法被识别
3. 外部模式若 `common.json` 不存在（但 `FILE "common.json"` 被声明），moc/加载会异常
4. `supportUris()` 过宽会让 tab 出现在不支持对象上（例如 `computer:///`）
5. **CMake 安装路径错误**导致 Peony 扫描不到 `.so`

## 质量检查清单（生成后要确认）

1. `XxxPropertiesPageFactory::pluginType()` 返回 `PluginInterface::PropertiesWindowPlugin`
2. `XxxPropertiesPageFactory::createTabPage()` 返回 `PropertiesWindowTabIface*`（不是 QWidget）
3. `tabOrder()` 合理（数字越小越靠前的风格与现有实现一致）
4. 内置模式：已把工厂注册到 `PropertiesWindowPluginManager`
5. 外部模式：有 `Q_PLUGIN_METADATA`，并安装到 **`$(pkg-config --variable=libdir peony)/peony-extensions`**
6. **外部模式**：已按用户选择使用 **CMake 或 qmake**（未擅自假设）
7. `common.json` 的 `version` 与主程序版本匹配
8. 内置模式下 `.pri` 里包含所有新增 `.cpp`
