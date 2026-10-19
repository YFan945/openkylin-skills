---
name: peony-menu-plugin
description: >-
  Develops Peony (UKUI/Kylin file manager) Qt context-menu extensions via
  MenuPluginInterface. Use when adding or modifying right-click menu plugins,
  peony-extensions menu code, menu-plugin-iface.h implementations, or when
  the user mentions Peony 右键菜单、文管插件、MenuPlugin、侧边栏/桌面菜单。
  Before generating or editing build files, ask whether the project uses CMake
  or qmake unless the user already stated it.
---

# Peony 右键菜单（Menu）插件开发

面向本仓库及同类 Peony 第三方扩展：用 C++ Qt 插件实现文管右键菜单项。

## 工作流：先确认构建系统（询问式）

**在生成或修改工程文件（`CMakeLists.txt`、`.pro`）、或给出具体编译命令之前，须先向用户确认：**

1. 该菜单插件工程计划用 **CMake** 还是 **qmake（.pro）** 构建？
2. 若用户已在对话中明确说明（例如「用 CMake」「沿用仓库里的 .pro」），则**无需重复追问**，按其所选路径编写配置与命令。
3. 若用户未说明、或只说「做个右键菜单插件」等模糊需求：**先提问二选一**，不要默认假设某一种构建方式。

**选择建议（可简要告知用户，不作为强制）：**

- **qmake**：与本仓库 `peony-extensions`、示例 `peony-qt-menu-plugin-example` 等一致，复制 `common.pri` / `plugin-iface.pri` 成本低。
- **CMake**：适合已统一用 CMake 的发行版打包、或团队规范为 CMake 的独立仓库；通过 **pkg-config 的 `peony` 模块** 链上 libpeony 与头文件。

下文「实现清单」「menuActions」等与构建系统无关；**构建、安装、验证**按用户所选分 CMake / qmake 两节执行。

## 工作原理（摘要）

- Peony 通过 **Qt 插件**加载扩展；链接 **`libpeony`**，实现头文件中的接口。
- 运行时从 **`$libdir/peony-extensions`** 加载 `.so`（与 **`pkg-config peony` 的 `libdir`** 一致；本仓库 `.pro` 常用 `target.path = $$[QT_INSTALL_LIBS]/peony-extensions`，在 Debian/Ubuntu x86_64 上常对应 **`/usr/lib/x86_64-linux-gnu/peony-extensions`**）。
- 可选 **`common.json`**：内含与 Peony 一致的 **`version`**，用于二进制兼容检查；不提供则跳过检查，但仍应避免依赖 libpeony 中插件接口之外的非稳定 API。

## 实现清单

1. **依赖（开发机）**：`libpeony-dev`、`libpeony`（版本与目标 Peony 一致）、`peony` / `peony-common` 等发行版包；CMake 工程另需系统提供 **`peony.pc`**（通常随 `libpeony-dev` 安装）。
2. **新建共享库**：须为 **Qt 插件**形态（qmake：`TEMPLATE = lib` + `CONFIG += plugin`；CMake：见下文 **`MODULE`** 目标）。
3. **插件类**（与仓库内 `ShareMenuPlugin`、`EngrampaMenuPlugin` 等一致）：
   - 公有继承：`QObject` + `Peony::MenuPluginInterface`
   - `Q_OBJECT`、`Q_PLUGIN_METADATA(IID MenuPluginInterface_iid FILE "common.json")`、`Q_INTERFACES(Peony::MenuPluginInterface)`
4. **必须实现的接口**见 [reference.md](reference.md)；核心逻辑在 **`menuActions`**。

## menuActions 要点

```cpp
QList<QAction *> menuActions(
    Types types,
    const QString &uri,
    const QStringList &selectionUris) override;
```

| 参数 | 含义 |
|------|------|
| `types` | 触发位置：`DesktopWindow`（桌面）、`DirectoryView`（文管视图）、`SideBar`（侧边栏）。按场景分支，勿假设只有一种。 |
| `uri` | 当前上下文目录/位置的 URI（可做目录过滤）。 |
| `selectionUris` | 当前选中项 URI 列表；空表示可能仅背景菜单。 |

**常见约定（本仓库多处沿用）**：

- 对 **`trash://`**、**`recent://`** 等通常直接返回空列表。
- 仅处理 **`file:`** 时：用 `QUrl` 解析，检查 `scheme()`。
- 多选/单选：用 `selectionUris.count()` 区分。
- 返回的 **`QAction*`** 一般由框架管理生命周期；子菜单用 **`QMenu`** 挂到 `QAction::setMenu()`。lambda 内捕获 URI 时注意拷贝字符串，避免悬空引用。
- 若需触发角标刷新：在合适处调用 **`EmblemProviderManager::getInstance()->queryAsync(uri)`**（需已注册对应 `EmblemProvider`），与角标插件配合。

## 与本仓库对齐

- 参考实现：`peony-share/peony-share-menu-plugin/`、`peony-engrampa-menu-plugin/`、`peony-set-wallpaper/`、`peony-bluetooth-plugin/`、`peony-drive-rename/`（**SideBar**）、`peony-menu-plugin-mate-terminal/`。
- 公共配置：`common.pri` 引入根目录 **`common.json`**（`DISTFILES`）；发布安装时需保证 **`common.json` 与插件 `.so` 同目录**或可被发现（与 `Q_PLUGIN_METADATA` 路径一致）。在「自定义项目目录独立开发」时，建议把 `common.pri`/`common.json` 复制或软链到你的工程，并让 `INCLUDEPATH`/`include()` 指向正确位置。
- 单元测试加载插件：`tests/extensions-test/tst_extensionstest.cpp` 中对 `menuActions` 的调用方式可参考。

## 新建插件时的最小模板

**头文件**（替换类名、导出宏、翻译域）：

```cpp
#include "your-plugin_global.h"
#include <menu-plugin-iface.h>
#include <QObject>
#include <QtPlugin>

namespace Peony {

class YOURPLUGIN_EXPORT YourMenuPlugin : public QObject, public MenuPluginInterface
{
    Q_OBJECT
    Q_PLUGIN_METADATA(IID MenuPluginInterface_iid FILE "common.json")
    Q_INTERFACES(Peony::MenuPluginInterface)

public:
    explicit YourMenuPlugin(QObject *parent = nullptr);

    PluginInterface::PluginType pluginType() override { return PluginInterface::MenuPlugin; }
    const QString name() override;
    const QString description() override;
    const QIcon icon() override { return QIcon::fromTheme(QStringLiteral("")); } // 或具体图标名；返回类型以 plugin-iface.h 为准
    void setEnable(bool enable) override { m_enable = enable; }
    bool isEnable() override { return m_enable; }

    QString testPlugin() override { return QString(); } // 文管未使用，返回任意字符串即可
    QList<QAction *> menuActions(Types types, const QString &uri, const QStringList &selectionUris) override;

private:
    bool m_enable = true;
};

}
```

**cpp 骨架**：

```cpp
#include "your-menu-plugin.h"
#include <QAction>
#include <QMenu>
#include <QUrl>

using namespace Peony;

QList<QAction *> YourMenuPlugin::menuActions(Types types, const QString &uri, const QStringList &selectionUris)
{
    QList<QAction *> actions;
    if (uri.startsWith(QStringLiteral("trash://")) || uri.startsWith(QStringLiteral("recent://")))
        return actions;

    if (types == DirectoryView || types == DesktopWindow) {
        QUrl u(uri);
        if (u.scheme() == QStringLiteral("file") && !selectionUris.isEmpty()) {
            QAction *a = new QAction(tr("Your action"), nullptr);
            QObject::connect(a, &QAction::triggered, a, [selectionUris]() {
                // use selectionUris.first() 等；以 a 为 context 便于随 QAction 释放断开连接
            });
            actions << a;
        }
    }
    return actions;
}
```

## 文档与接口全文

完整接口表、父类 `PluginInterface` 说明见 [reference.md](reference.md)。

## 构建、安装与验证

### 扩展目录（qmake 与 CMake 通用）

Peony 实际扫描的目录是 **「与 libpeony 相同的库目录」下的 `peony-extensions`**，而不是任意的 `lib` 或 `lib64`。请以 **`pkg-config peony` 的 `libdir`** 为准（与 qmake 的 **`QT_INSTALL_LIBS`** 在典型系统上应一致）。

在 shell 中查看本机扩展目录：

- **推荐（与 libpeony 对齐）**：`EXT_DIR="$(pkg-config --variable=libdir peony)/peony-extensions"`
- **已装 qmake 时（交叉核对）**：`EXT_DIR="$(qmake -query QT_INSTALL_LIBS)/peony-extensions"`
- **仅有 Qt pc、无 peony pc 时**：`EXT_DIR="$(pkg-config --variable=libdir Qt5Core)/peony-extensions"`（Qt6 将 `Qt5Core` 换为 `Qt6Core`）

**CMake 常见误区**：`include(GNUInstallDirs)` 后的 **`${CMAKE_INSTALL_LIBDIR}/peony-extensions`** 在 Debian/Ubuntu **多架构** 或 **`lib` / `lib64` 与 Qt 不一致** 时，可能装到 **`/usr/lib/peony-extensions`**、**`/usr/lib64/peony-extensions`** 等文管**不会**加载的路径。独立插件工程应 **默认用 `pkg-config --variable=libdir peony` 拼出 `…/peony-extensions`**，或提供可覆盖的 **`PEONY_EXTENSIONS_INSTALL_DIR`**（见下文 CMake 骨架）。

安装后应保证 **`lib<目标名>.so`**（或工程约定的插件名）与 **`common.json`**（若使用元数据文件）位于 **`$EXT_DIR`**，可用 `ls "$EXT_DIR"` 与系统自带插件同目录核对。

---

### A. qmake 构建

1. 在插件工程目录编译：
   - `qmake <你的工程名>.pro`
   - `make -j$(nproc)`
2. 确认产物已生成共享库（名称通常形如 `libpeony-xxx.so`）：
   - 检查工程目录下是否存在你的目标 `.so`
   - 用 `ldd <你的目标>.so` 快速排除依赖问题（可选）
3. 安装：
   - 若 `.pro` 已设置 `target.path = $$[QT_INSTALL_LIBS]/peony-extensions` 且 `INSTALLS += target`：`sudo make install`
   - 否则手动：`cp` 插件 `.so` 与 `common.json` 到 `"$EXT_DIR"/`
4. 验证：重启 Peony / 重新登录，在对应 `types` 与 `file:` 场景下检查右键菜单。

---

### B. CMake 构建

适用于独立仓库或已与主工程统一的 CMake 布局。要点：**Qt 插件模块（`MODULE`）** + **`pkg_check_modules(peony)`** + 安装目录与 **`pkg-config peony` 的 `libdir`** 对齐（见上文「扩展目录」）。

**示例 `CMakeLists.txt`骨架**（按实际源文件与目标名替换；Qt 主版本以目标机 Peony 为准，常见为 Qt5）：

```cmake
cmake_minimum_required(VERSION 3.16)
project(peony_your_menu_plugin LANGUAGES CXX)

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
# 若目标环境为 Qt6：find_package(Qt6 REQUIRED COMPONENTS Widgets) 并将下文 Qt5::Widgets 改为 Qt6::Widgets

add_library(peony-your-menu-plugin MODULE
    your-menu-plugin.cpp
    # your-menu-plugin.h 仅头文件可不加，若需显式可列出
)

target_link_libraries(peony-your-menu-plugin PRIVATE
    Qt5::Widgets
    PkgConfig::PEONY
)

# 与 qmake 插件命名习惯一致：生成 libpeony-your-menu-plugin.so
set_target_properties(peony-your-menu-plugin PROPERTIES
    PREFIX "lib"
    OUTPUT_NAME "peony-your-menu-plugin"
)

install(TARGETS peony-your-menu-plugin
    LIBRARY DESTINATION "${PEONY_EXTENSIONS_INSTALL_DIR}"
)
install(FILES common.json
    DESTINATION "${PEONY_EXTENSIONS_INSTALL_DIR}"
)
```

**说明**：

- **`peony` pc 文件**中的 `Cflags`/`Requires` 会随发行版变化；`PkgConfig::PEONY` 会把编译选项传给目标。若仍报找不到 `menu-plugin-iface.h`，检查是否已安装 **`libpeony-dev`**，以及 `PKG_CONFIG_PATH` 是否包含自定义前缀下的 `.pc`。
- **安装路径**：默认 **`PEONY_EXTENSIONS_INSTALL_DIR`** 来自 **`$(pkg-config --variable=libdir peony)/peony-extensions`**，避免误装到 **`${CMAKE_INSTALL_LIBDIR}/peony-extensions`**。交叉编译、自定义 sysroot 或打包机与运行机库布局不同时，可在配置时指定：`-DPEONY_EXTENSIONS_INSTALL_DIR=/正确路径/peony-extensions`。
- 需要 **gio / glib** 等时，可在 `target_link_libraries` 中增加 `PkgConfig::GIO` 等（先 `pkg_check_modules`），与仓库内 `.pro` 的 `PKGCONFIG +=` 等价。
- **`Q_PLUGIN_METADATA(... FILE "common.json")`** 要求构建时源码树或包含路径下能解析到 `common.json`；安装阶段务必 **`install(FILES common.json ...)`** 或与 `.so` 同目录拷贝。
- 翻译 `.ts`：可用 `qt5_add_translation` / `Qt6` 对应宏生成 `.qm`，并在插件内 `QTranslator` 加载，与 qmake 工程一致。

**典型命令**：

```bash
cmake -S . -B build -DCMAKE_INSTALL_PREFIX=/usr
cmake --build build -j"$(nproc)"
sudo cmake --install build
```

安装后核对：`ls "$(pkg-config --variable=libdir peony)/peony-extensions"` 中应出现你的 **`libpeony-….so`** 与 **`common.json`**。

本地验证而不安装到 `/usr` 时，若 Peony 不会扫描 `$HOME/.local` 下的扩展目录，请 **`cp` 到上文 `EXT_DIR`** 做运行时测试，或显式设置 **`PEONY_EXTENSIONS_INSTALL_DIR`** 指向可加载目录。

---

## 自检

- [ ] 已按用户选择使用 **CMake 或 qmake**（未擅自假设）
- [ ] `pluginType()` 返回 **`MenuPlugin`**
- [ ] `menuActions` 已按 **`types`**、**`scheme`**、**特殊 URI** 过滤
- [ ] **`common.json`** 中 **version** 与目标 Peony 版本一致（若使用）
- [ ] `.so` 安装到 **Peony 运行时扩展目录**（`EXT_DIR="$(pkg-config --variable=libdir peony)/peony-extensions"`；CMake 勿误用仅 **`CMAKE_INSTALL_LIBDIR`** 的路径）
- [ ] **qmake**：`qmake` + `make` 无错误，`.so` 已生成
- [ ] **CMake**：`cmake --build` 无错误，`cmake --install` 或手动拷贝后 `.so` 与 `common.json` 均在 `peony-extensions`
- [ ] 验证：重启 Peony 后右键菜单中能看到对应菜单项
- [ ] 翻译：需要时 `QTranslator` + `TRANSLATIONS` / `qt5_add_translation`，与仓库其他插件一致
