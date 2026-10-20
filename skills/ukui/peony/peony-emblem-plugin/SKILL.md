---
name: peony-emblem-plugin
description: >-
  Generates Peony-Qt emblem/badge provider plugins. Use when the user asks to
  add file emblems (角标) to Peony views, by implementing EmblemPluginInterface
  and an EmblemProvider that returns emblem icon names per file URI.
  Before generating or editing build files, ask whether the project uses CMake
  or qmake unless the user already stated it.
---

# Peony 角标（Emblem）插件生成 Skill

## 工作流：先确认构建系统（询问式）

**在生成或修改 `CMakeLists.txt`、`.pro`，或给出具体编译命令之前，须先向用户确认：**

1. 该插件工程计划用 **CMake** 还是 **qmake（.pro）** 构建？
2. 若用户已明确说明，则**无需重复追问**。
3. 若未说明：**先提问二选一**，不要默认假设。

**选择建议**：**qmake** 与 `peony-extensions` / `common.pri` 一致；**CMake** 适合独立仓库，用 **`pkg-config peony`**。

下文角标逻辑与构建无关；**构建、安装**按 **A. qmake** / **B. CMake** 执行。

## 目标

只实现“角标插件”（不包含右键菜单部分），生成一个外部 `.so` 插件：

1. 一个 `EmblemProvider`：根据 `uri` 返回 `QStringList` 的角标图标名
2. 一个 `EmblemPluginInterface` 插件入口：`create()` 返回该 provider
3. 可被 `plugin-manager` 自动加载并注册到 `EmblemProviderManager`

> 参考实现：你给的 `peony-test-menu-plugin` 里 `PeonyTestEmblemProvider`。

## 角标体系怎么接入（必须记住）

1. 外部插件被加载后，`plugin-manager` 会检测：
   - `plugin->pluginType() == PluginInterface::EmblemPlugin`
   - 并 `dynamic_cast<EmblemPluginInterface *>`
2. 随后执行：
   - `EmblemProviderManager::getInstance()->registerProvider(p->create())`
3. provider 的 `getFileEmblemIcons(uri)` 被调用，用结果设置到 `FileInfo` 的属性里
4. 视图层会读取对应 `emblemKey()` 的字符串列表并展示图标

## 需要实现的核心类

### 1) EmblemProvider 子类（YourEmblemProvider）

文件建议：
- `your-plugin/app/your-emblem-provider.h`
- `your-plugin/app/your-emblem-provider.cpp`

provider 示例骨架（只需把 provider 内部逻辑换成你自己的规则）：

```cpp
#include <emblem-provider.h>
#include <QObject>

class YourEmblemProvider : public Peony::EmblemProvider {
    Q_OBJECT
public:
    static YourEmblemProvider *getInstance();

    const QString emblemKey() override {
        return QStringLiteral("your-emblem-key");
    }

    QStringList getFileEmblemIcons(const QString &uri) override {
        // 例：从元数据读取（仿 peony-test-menu-plugin）
        // auto metaInfo = PeonyMetadataInfo::fromUri(uri);
        // if (!metaInfo) return {};
        // return metaInfo->getMetadataInfoStringListV(YOUR_KEY);
        return {};
    }

private:
    explicit YourEmblemProvider(QObject *parent = nullptr);
};
```

角标 icon 列表约定：
- `QStringList` 里存的是 **主题中的图标名**（例如 `folder-music-symbolic`）

如果你不想依赖元数据，你也可以在这里直接用 `uri` 判断（比如看文件扩展名/大小/类型）。

### 2) EmblemPluginInterface 插件入口（YourEmblemPlugin）

文件建议：
- `your-plugin/app/your-emblem-plugin.h`
- `your-plugin/app/your-emblem-plugin.cpp`

入口骨架（关键点在 `Q_PLUGIN_METADATA` + `create()` + `pluginType()`）：

```cpp
#include <QObject>
#include <emblem-plugin-iface.h>

class YourEmblemPlugin : public QObject, public Peony::EmblemPluginInterface {
    Q_OBJECT
    Q_PLUGIN_METADATA(IID EmblemPluginInterface_iid FILE "common.json")
    Q_INTERFACES(Peony::EmblemPluginInterface)
public:
    explicit YourEmblemPlugin(QObject *parent = nullptr);

    PluginInterface::PluginType pluginType() override {
        return PluginInterface::EmblemPlugin;
    }
    const QString name() override { return tr("Your Emblem Plugin"); }
    const QString description() override { return tr("Adds file emblems."); }
    const QIcon icon() override { return QIcon::fromTheme("emblem-symbolic"); }
    void setEnable(bool enable) override { m_enable = enable; }
    bool isEnable() override { return m_enable; }

    Peony::EmblemProvider *create() override {
        return YourEmblemProvider::getInstance();
    }

private:
    bool m_enable = true;
};
```

注意：
- `FILE "common.json"` 对应的 JSON 必须包含与主程序一致的 `version`（例如你们扩展目录的 `common.json`）
- `pluginType()` 一定要返回 `PluginInterface::EmblemPlugin`
- `PluginInterface::icon()` 的返回类型以 **`plugin-iface.h`** 为准（常见为 **`const QIcon icon()`**）

## 构建、安装与验证

### 扩展目录（qmake 与 CMake 通用）

Peony 从 **`$(pkg-config --variable=libdir peony)/peony-extensions`** 加载插件。**CMake 默认安装路径**应与 **`pkg-config peony` 的 libdir** 对齐，使用 **`PEONY_EXTENSIONS_INSTALL_DIR`**（与 Peony 右键菜单 skill 一致），避免误用仅 **`${CMAKE_INSTALL_LIBDIR}/peony-extensions`**。

```bash
EXT_DIR="$(pkg-config --variable=libdir peony)/peony-extensions"
```

---

### A. qmake 外部 .so 配置（只做角标插件）

参考你现有的外部扩展（例如 `peony-share`、`peony-test-menu-plugin`）写法：

关键点：
- `TEMPLATE = lib`
- `CONFIG += plugin`
- `include(../../common.pri)`（如果在 `peony-extensions` 体系内；独立开发可用 `include($$PWD/common.pri)`）
- `PKGCONFIG += peony`
- `target.path = $$[QT_INSTALL_LIBS]/peony-extensions`
- `DISTFILES` 把 `common.json` 与翻译 `.ts`（如果有）加入

示例：

```qmake
QT += core gui widgets
TARGET = your-emblem
TEMPLATE = lib

include($$PWD/common.pri)

PKGCONFIG += peony

CONFIG += link_pkgconfig c++11 plugin debug
DEFINES += YOURPLUGIN_LIBRARY

SOURCES += your-emblem-provider.cpp your-emblem-plugin.cpp
HEADERS += your-emblem-provider.h your-emblem-plugin.h

target.path = $$[QT_INSTALL_LIBS]/peony-extensions
INSTALLS += target

commonjson.path = $$[QT_INSTALL_LIBS]/peony-extensions
commonjson.files = $$PWD/common.json
INSTALLS += commonjson
DISTFILES += $$PWD/common.json
```

**命令**：`qmake your-emblem.pro` → `make` → `sudo make install`。

---

### B. CMake 构建

```cmake
cmake_minimum_required(VERSION 3.16)
project(peony_your_emblem_plugin LANGUAGES CXX)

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

add_library(your-emblem MODULE
    your-emblem-provider.cpp
    your-emblem-plugin.cpp
)

target_link_libraries(your-emblem PRIVATE
    Qt5::Widgets
    PkgConfig::PEONY
)

set_target_properties(your-emblem PROPERTIES
    PREFIX "lib"
    OUTPUT_NAME "peony-your-emblem"
)

install(TARGETS your-emblem
    LIBRARY DESTINATION "${PEONY_EXTENSIONS_INSTALL_DIR}"
)
install(FILES common.json
    DESTINATION "${PEONY_EXTENSIONS_INSTALL_DIR}"
)
```

**典型命令**：`cmake -S . -B build -DCMAKE_INSTALL_PREFIX=/usr` → `cmake --build build` → `sudo cmake --install build`。

---

## 刷新角标（测试必需）

你有两种常见方式触发刷新：

1. 你在“改变了 emblems 元数据”的地方调用：
   - `EmblemProviderManager::getInstance()->queryAsync(uri);`
2. 你的 provider 在合适时机触发：
   - `emit requestUpdateFile(uri);` 或 `emit requestUpdateAllFiles();`

> 你给的 `peony-test-menu-plugin` 就是在改 metadata 后调用 `queryAsync(...)`，这是一种好用的测试方式。

## 最小验收标准

1. 编译出外部 `.so`，安装到 **`$EXT_DIR`**
2. 运行 Peony 后，打开某个文件夹视图
3. 对满足条件的文件，角标图标可见（证明 provider 的 `getFileEmblemIcons(uri)` 生效）

## 自检

- [ ] 已按用户选择使用 **CMake 或 qmake**
- [ ] `.so` 与 **`common.json`** 均在 **`$(pkg-config --variable=libdir peony)/peony-extensions`**
