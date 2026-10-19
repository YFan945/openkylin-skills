---
name: peony-directory-view-plugin
description: >-
  Implements Peony custom directory view plugins using DirectoryViewPluginIface2.
  Use when adding a new view type for specific URIs (e.g. computer:///),
  similar to peony-extension-computer-view and internal ListViewFactory2.
  Before generating or editing build files for an external .so project, ask
  whether the project uses CMake or qmake unless the user already stated it.
---

# Peony 视图插件（DirectoryViewPluginIface2）Skill

## 工作流：先确认构建系统（询问式）

**在为外部 `.so` 工程生成或修改 `CMakeLists.txt`、`.pro`，或给出具体编译命令之前，须先向用户确认：**

1. 该插件工程计划用 **CMake** 还是 **qmake（.pro）** 构建？
2. 若用户已明确说明（例如「用 CMake」「沿用仓库里的 .pro」），则**无需重复追问**。
3. 若未说明：**先提问二选一**，不要默认假设某一种构建方式。

**选择建议（可简要告知用户）：**

- **qmake**：与 `peony-extensions` 仓库、`common.pri` / `plugin-iface.pri` 一致，复制成本低。
- **CMake**：适合独立仓库或发行版统一 CMake；通过 **`pkg-config peony`** 链上 libpeony 与头文件。

下文接口说明、视图实现与构建系统无关；**构建、安装、验证**按用户所选分 **A. qmake** / **B. CMake** 执行。

## 适用场景

当你要实现“某个 URI 下的自定义视图”（例如 `computer:///`、`xxx:///`）时使用本 skill。  
目标是生成一个可编译、可加载的外部 `.so` 视图插件。

参考实现：
- 外部插件：`/home/xwj/Project/Project/peony-extensions-v11/peony-extensions/peony-extension-computer-view/peony-computer-view-plugin.*`
- 内部视图工厂：`libpeony-qt/controls/directory-view/directory-view-factory/list-view-factory.*`（`ListViewFactory2`）

## 必须实现的接口

接口文件：`plugin-iface/directory-view-plugin-iface2.h`  
类：`Peony::DirectoryViewPluginIface2`

需要实现这些方法（签名不能错）：

1. `QString viewIdentity()`
2. `QString viewName()`
3. `QIcon viewIcon()`
4. `bool supportUri(const QString &uri)`
5. `int zoom_level_hint()`
6. `int minimumSupportedZoomLevel()`
7. `int maximumSupportedZoomLevel()`
8. `int priority(const QString &directoryUri)`
9. `bool supportZoom()`
10. `DirectoryViewWidget *create()`

## 插件入口类骨架（外部 .so）

```cpp
#include <QObject>
#include <peony-qt/directory-view-plugin-iface2.h>

class YourViewPlugin : public QObject, public Peony::DirectoryViewPluginIface2
{
    Q_OBJECT
    Q_PLUGIN_METADATA(IID DirectoryViewPluginIface2_iid FILE "common.json")
    Q_INTERFACES(Peony::DirectoryViewPluginIface2)
public:
    explicit YourViewPlugin(QObject *parent = nullptr);

    // PluginInterface
    PluginType pluginType() override { return PluginType::DirectoryViewPlugin2; }
    const QString name() override { return QObject::tr("Your View"); }
    const QString description() override { return QObject::tr("Custom directory view"); }
    const QIcon icon() override { return QIcon::fromTheme("view-list-symbolic"); }
    void setEnable(bool enable) override { Q_UNUSED(enable) }
    bool isEnable() override { return true; }

    // DirectoryViewPluginIface2
    QString viewIdentity() override { return QStringLiteral("Your View"); }
    QString viewName() override { return name(); }
    QIcon viewIcon() override { return icon(); }
    bool supportUri(const QString &uri) override { return uri == QStringLiteral("yourscheme:///"); }

    int zoom_level_hint() override { return -1; }              // 不支持缩放可用 -1
    int minimumSupportedZoomLevel() override { return -1; }
    int maximumSupportedZoomLevel() override { return -1; }

    int priority(const QString &directoryUri) override {
        return directoryUri == QStringLiteral("yourscheme:///") ? 1 : -1;
    }
    bool supportZoom() override { return false; }

    Peony::DirectoryViewWidget *create() override;
};
```

> 说明：`computer-view` 的做法是 `supportUri("computer:///")` + `priority()` 返回 1 来优先命中该 URI。

## 视图容器实现建议

在插件内实现一个 `DirectoryViewWidget` 子类作为真正视图容器（如 `ComputerViewContainer`）：

- 负责 model/proxy/delegate/view 组装
- 处理刷新、选中、右键菜单、拖拽等交互（按你的需求）
- 若只是最小可运行版，可先做一个只读列表/卡片容器

`create()` 里返回这个容器实例：

```cpp
Peony::DirectoryViewWidget *YourViewPlugin::create()
{
    return new YourViewContainer;
}
```

## URI 命中与优先级规则

1. `supportUri(uri)`：判断该 view 是否支持当前目录 URI
2. `priority(directoryUri)`：当多个 view 都支持时，优先级高的先被选
3. 若是专属 URI（如 `computer:///`），推荐：
   - `supportUri()` 精确匹配
   - `priority()` 命中返回 `1`，未命中返回 `-1`

## 缩放策略建议

- 不支持缩放（像“计算机页”）：  
  `supportZoom() == false`，三个 zoom 值可返回 `-1`
- 支持缩放（像列表/图标视图）：  
  给出合理区间，如 `hint=24, min=0, max=40`

## 构建、安装与验证

### 扩展目录（qmake 与 CMake 通用）

Peony 从 **`$(pkg-config --variable=libdir peony)/peony-extensions`** 加载外部插件（与 **`QT_INSTALL_LIBS/peony-extensions`** 在典型系统上一致）。**勿**仅用 **`${CMAKE_INSTALL_LIBDIR}/peony-extensions`** 作为 CMake 默认安装路径，以免在多架构或 `lib`/`lib64` 下装错目录；应使用下文 **`PEONY_EXTENSIONS_INSTALL_DIR`**（与 Peony 右键菜单 skill 一致）。

快速查看本机扩展目录：

```bash
EXT_DIR="$(pkg-config --variable=libdir peony)/peony-extensions"
echo "$EXT_DIR"
```

安装后核对：`ls "$EXT_DIR"` 中应出现你的 **`libpeony-….so`** 与 **`common.json`**。

---

### A. qmake 构建（外部插件，支持独立目录开发）

最小模板：

```qmake
QT += core gui widgets

# 说明：
# - 若你在 `peony-extensions` 体系内开发（common.pri 在工程父目录），可改回 `include(../common.pri)`；
# - 若你在自定义项目目录独立开发，把 peony-extensions 的 `common.pri` 复制/软链到本工程根目录，
#   然后这里使用 `include($$PWD/common.pri)`。
include($$PWD/common.pri)

TARGET = peony-your-view
TEMPLATE = lib

PKGCONFIG += peony gio-2.0 glib-2.0 gio-unix-2.0
CONFIG += link_pkgconfig no_keywords c++11 plugin debug

SOURCES += your-view-plugin.cpp your-view-container.cpp
HEADERS += your-view-plugin.h   your-view-container.h

DISTFILES += $$PWD/common.json

commonjson.path = $$[QT_INSTALL_LIBS]/peony-extensions
commonjson.files = $$PWD/common.json
INSTALLS += commonjson

target.path = $$[QT_INSTALL_LIBS]/peony-extensions
INSTALLS += target
```

`common.json` 至少包含版本（与目标 Peony 一致）：

```json
{
  "version": "3.2.2"
}
```

**命令**：`qmake your-view.pro` → `make -j$(nproc)` → `sudo make install`（若已配置 `INSTALLS`）。

---

### B. CMake 构建（外部插件）

要点：**`MODULE`** + **`pkg_check_modules(peony)`** + 安装目录与 **`pkg-config peony` 的 libdir** 对齐；若 `.pro` 中链接了 gio，CMake 侧可同样 **`pkg_check_modules` gio-2.0** 并 `target_link_libraries`。

```cmake
cmake_minimum_required(VERSION 3.16)
project(peony_your_view_plugin LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_AUTOMOC ON)

find_package(PkgConfig REQUIRED)
pkg_check_modules(PEONY REQUIRED IMPORTED_TARGET peony)
pkg_check_modules(GIO REQUIRED IMPORTED_TARGET gio-2.0)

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

add_library(peony-your-view-plugin MODULE
    your-view-plugin.cpp
    your-view-container.cpp
)

target_link_libraries(peony-your-view-plugin PRIVATE
    Qt5::Widgets
    PkgConfig::PEONY
    PkgConfig::GIO
)

set_target_properties(peony-your-view-plugin PROPERTIES
    PREFIX "lib"
    OUTPUT_NAME "peony-your-view-plugin"
)

install(TARGETS peony-your-view-plugin
    LIBRARY DESTINATION "${PEONY_EXTENSIONS_INSTALL_DIR}"
)
install(FILES common.json
    DESTINATION "${PEONY_EXTENSIONS_INSTALL_DIR}"
)
```

**典型命令**：

```bash
cmake -S . -B build -DCMAKE_INSTALL_PREFIX=/usr
cmake --build build -j"$(nproc)"
sudo cmake --install build
```

交叉编译或库布局特殊时：`-DPEONY_EXTENSIONS_INSTALL_DIR=/正确路径/peony-extensions`。

---

## 加载链路（便于排查）

1. `plugin-manager.cpp` 扫描 `peony-extensions` 动态库
2. 识别 `pluginType()==DirectoryViewPlugin2`
3. 注册到 `DirectoryViewFactoryManager2::registerFactory(p->viewIdentity(), p)`
4. 打开目录时由 `DirectoryViewFactoryManager2` 选择可用 view

## 最小验收

1. `.so` 编译成功并安装到 **`$EXT_DIR`**（见上文）
2. 打开目标 URI（如 `computer:///`）时命中你的 view
3. `viewIdentity/viewName/viewIcon` 在 UI 可见（切换菜单/显示区域）

## 常见坑

1. `pluginType()` 返回错：必须是 `DirectoryViewPlugin2`
2. `Q_PLUGIN_METADATA` IID 写错：必须 `DirectoryViewPluginIface2_iid`
3. `supportUri()` 过宽导致误命中普通目录
4. `priority()` 一直返回高值导致抢占默认视图
5. 只写了 plugin 类，没实现可用 `DirectoryViewWidget`，导致 `create()` 无法正常工作
6. CMake 安装路径误用仅 **`CMAKE_INSTALL_LIBDIR`**，导致 Peony 扫描不到 `.so`

## 自检

- [ ] 已按用户选择使用 **CMake 或 qmake**（未擅自假设）
- [ ] `.so` 与 **`common.json`** 均在 **`$(pkg-config --variable=libdir peony)/peony-extensions`**
- [ ] **`common.json`** 中 **version** 与目标 Peony 一致（若使用）
