---
name: peony-vfs-info-plugin
description: >-
  Implements Peony VFSInfo plugins (VFSInfoPluginIface) for virtual locations,
  sidebar entries, custom URI schemes, and path mapping. Supports both built-in
  registration in libpeony-qt and external .so plugins in peony-extensions.
  When generating build files for an external .so project, ask whether the
  project uses CMake or qmake unless the user already stated it.
---

# Peony VFS 信息插件（VFSInfoPluginIface）

## 工作流：模式与构建系统

### 内置 vs 外部 .so

1. **内置模式**：代码在 `libpeony-qt`，由 `VFSInfoPluginManager` 构造时手工注册（跟随主工程构建，**不涉及**独立 CMake/qmake 二选一）。
2. **外部 .so 模式**：代码在独立工程，由 `PluginManager` 动态加载。

### 外部 .so：先确认 CMake 还是 qmake

**在为外部 `.so` 工程生成或修改 `CMakeLists.txt`、`.pro`，或给出具体编译命令之前，须先向用户确认：**

1. 该工程计划用 **CMake** 还是 **qmake（.pro）** 构建？
2. 若用户已明确说明，则**无需重复追问**。
3. 若未说明：**先提问二选一**，不要默认假设。

**选择建议**：**qmake** 与 `peony-extensions` / `common.pri` 一致；**CMake** 用 **`pkg-config peony`**（及需要的 **gio** 等），安装目录使用 **`PEONY_EXTENSIONS_INSTALL_DIR`**（与 Peony 右键菜单 skill 一致）。

本 skill 用于实现 `scheme:///` 虚拟位置、侧边栏入口、路径映射与文件操作；上文 **内置 / 外部** 两种落地方式详见下节。

## 核心架构

1. **VFSInfo 元数据层**：`VFSInfoPluginIface`  
   文件：`plugin-iface/vfs-info-plugin-iface.h`
2. **GVfs 桥接层**：`CustomVFSInternalPlugin` + `CustomVFSFile`  
   文件：`libpeony-qt/vfs/custom-vfs-file.cpp` 等
3. **注册中心**：`VFSInfoPluginManager`  
   文件：`libpeony-qt/vfs/vfs-info-plugin-manager.cpp`
4. **插件扫描入口**（外部 .so 时）  
   文件：`libpeony-qt/plugin-manager.cpp`

`pathScheme()` 是唯一键，同一 scheme 只能注册一次。

## 必须实现的接口

你的类必须实现 `VFSInfoPluginIface` 全部方法：

- 元数据：`name` / `description` / `icon` / `setEnable` / `isEnable`（签名以头文件为准）
- 协议：`pathScheme` / `holdInSideBar` / `displayName` / `displayIcon`
- 数据：`fileEnumerator` / `queryFile`
- 操作：`handerMakeDirectory` / `handerFileCreate` / `handerFileDelete`
- 操作：`handerFileCopy` / `handerFileMove` / `handerFileRename`
- 监听：`handerMonitorDirectory`
- 属性：`handleSetAttribute`

## 两种实现模式

### A. 内置模式（libpeony-qt 内）

适合需要与主仓强绑定的能力。

步骤：
- 新建 `YourVFSInfoPlugin` 类（通常不需要 `Q_PLUGIN_METADATA`）
- 在 `libpeony-qt/vfs/vfs-info-plugin-manager.cpp` 构造函数中：
  - `registerPlugin(new YourVFSInfoPlugin);`
- 把 `.h/.cpp` 加入 `libpeony-qt` 构建文件

参考：
- `IntelligentVFSInfoPlugin`
- `ProjectVFSInfoPlugin`

### B. 外部 .so 模式（peony-extensions）

适合可独立发布、可插拔升级的方案。

类声明必须包含：
- `QObject` 继承
- `Q_PLUGIN_METADATA(IID VFSInfoPluginInterface_iid FILE "common.json")`
- `Q_INTERFACES(Peony::VFSInfoPluginIface)`

并实现：
- `pluginType()` 返回 `PluginType::VFSINFOPlugin`

## 构建、安装与验证（仅外部 .so）

### 扩展目录（qmake 与 CMake 通用）

Peony 从 **`$(pkg-config --variable=libdir peony)/peony-extensions`** 加载外部插件。**CMake** 须使用 **`PEONY_EXTENSIONS_INSTALL_DIR`**（由 **`pkg-config peony` 的 libdir** 推导），勿仅用 **`${CMAKE_INSTALL_LIBDIR}/peony-extensions`**（与 Peony 右键菜单 skill 一致）。

```bash
EXT_DIR="$(pkg-config --variable=libdir peony)/peony-extensions"
echo "$EXT_DIR"
```

---

### A. qmake 模板（外部 .so）

```qmake
QT += core gui widgets dbus

# 说明：
# - 若你在 `peony-extensions` 体系内开发（common.pri 在工程父目录），可改回 `include(../common.pri)`；
# - 若你在自定义项目目录独立开发，把 peony-extensions 的 `common.pri`
#   复制/软链到本工程根目录，然后这里使用 `include($$PWD/common.pri)`。
include($$PWD/common.pri)

TARGET = peony-your-vfs-info-plugin
TEMPLATE = lib

PKGCONFIG += peony gio-2.0 glib-2.0 gio-unix-2.0
CONFIG += link_pkgconfig no_keywords c++11 plugin debug

SOURCES += your-vfs-info-plugin.cpp
HEADERS += your-vfs-info-plugin.h
DISTFILES += $$PWD/common.json

target.path = $$[QT_INSTALL_LIBS]/peony-extensions
INSTALLS += target

commonjson.path = $$[QT_INSTALL_LIBS]/peony-extensions
commonjson.files = $$PWD/common.json
INSTALLS += commonjson
```

`common.json` 至少包含：

```json
{
  "version": "3.2.2"
}
```

**命令**：`qmake your-vfs-info-plugin.pro` → `make -j$(nproc)` → `sudo make install`。

---

### B. CMake 模板（外部 .so）

```cmake
cmake_minimum_required(VERSION 3.16)
project(peony_your_vfs_info_plugin LANGUAGES CXX)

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

find_package(Qt5 REQUIRED COMPONENTS Widgets DBus)

add_library(peony-your-vfs-info-plugin MODULE
    your-vfs-info-plugin.cpp
)

target_link_libraries(peony-your-vfs-info-plugin PRIVATE
    Qt5::Widgets
    Qt5::DBus
    PkgConfig::PEONY
    PkgConfig::GIO
)

set_target_properties(peony-your-vfs-info-plugin PROPERTIES
    PREFIX "lib"
    OUTPUT_NAME "peony-your-vfs-info-plugin"
)

install(TARGETS peony-your-vfs-info-plugin
    LIBRARY DESTINATION "${PEONY_EXTENSIONS_INSTALL_DIR}"
)
install(FILES common.json
    DESTINATION "${PEONY_EXTENSIONS_INSTALL_DIR}"
)
```

**典型命令**：`cmake -S . -B build -DCMAKE_INSTALL_PREFIX=/usr` → `cmake --build build` → `sudo cmake --install build`。

交叉编译或库布局特殊时：`-DPEONY_EXTENSIONS_INSTALL_DIR=/正确路径/peony-extensions`。

---

## 路径映射实现建议

### 模式 1：固定根映射

- 例：`project:///a/b` -> `file:///home/xxx/Project/a/b`
- 常见流程：
  - `fileEnumerator(path)`：枚举真实目录，去掉真实根前缀，返回虚拟子路径
  - `queryFile(path)`：对真实 URI 执行 `g_file_query_info` 填充 `FileVFSInfo`
  - `hander*`：先把虚拟 URI 映射为真实 URI，再调用 GIO API

### 模式 2：分层虚拟树

- 根目录返回逻辑节点
- 子层再映射到真实文件（必要时做 URL 编码/解码）
- 参考 `IntelligentVFSInfoPlugin`

## 目录监听规范

`handerMonitorDirectory(HanderTransfer*, uri)` 中：
- 监听真实目录变化（如 `FileWatcher`）
- 把真实 URI 还原成虚拟路径
- 发出：
  - `fileCreate(path)`
  - `fileDelete(path)`
  - `fileChanged(path)`
  - `fileRenamed(oldPath, newPath)`

路径格式必须与 `fileEnumerator` 保持一致，否则 UI 不同步。

## 常见坑

- **scheme 冲突**：已有同名 `pathScheme()` 时，新插件会被忽略。
- **内置与外部重复实现**：同为 `project` 时通常只有一个生效。
- **只做侧边栏不做 VFSInfo**：无法完成 GVfs 访问链路。
- **路径规则不一致**：枚举、query、监视器返回路径风格不统一。
- **忘记 `pluginType()`**：外部 .so 不会被当作 VFSInfo 插件注册。
- **CMake 安装路径错误**：Peony 扫描不到 `.so`

## 验收清单

- [ ] 插件可编译并生成 `.so`
- [ ] **外部 .so**：已按用户选择使用 **CMake 或 qmake**
- [ ] `.so` 安装到 **`$(pkg-config --variable=libdir peony)/peony-extensions`**
- [ ] 启动后侧边栏出现目标入口（若 `holdInSideBar=true`）
- [ ] `scheme:///` 可打开，枚举/查询正常
- [ ] 新建/删除/复制/移动/重命名正常
- [ ] 文件变化可实时刷新
- [ ] 未与已有 scheme 冲突

## 代码锚点

- 接口：`plugin-iface/vfs-info-plugin-iface.h`
- 内置注册：`libpeony-qt/vfs/vfs-info-plugin-manager.cpp`
- 动态加载：`libpeony-qt/plugin-manager.cpp`
- GVfs 桥接：`libpeony-qt/vfs/vfs-plugin-manager.cpp`
- 侧边栏挂载：`libpeony-qt/model/side-bar-model.cpp`
- 参考实现：`libpeony-qt/vfs/project-vfs-info-plugin.*`
