---
name: create-peony-widget
description: 帮助用户生成一个peony widget插件项目，当用户请求“帮我生成一个peony桌面小插件”或者“帮我生成一个桌面小插件”或者“帮我生成一个桌面小部件”等类似请求时应该使用此技能。本技能也可以用于生成通用的ukui-quick插件，只是桌面相关的特有配置对通用插件可能无效果。
---

# create-peony-widget

## 功能描述

本技能是一个**通用的 ukui-quick widget 插件创建工具**，用于帮助用户创建基于ukui-quick widget 插件机制的桌面小插件。

本技能生成的插件完全遵循ukui-quick插件框架规范，支持：
- 纯 QML 实现的简单插件
- 带 C++ QML 扩展的复杂插件
- peony-qt-desktop 特有配置（Layer/Anchors 等）
- 其他基于ukui-quick 框架的桌面应用

## 使用场景

当用户需要：
- **创建 ukui-quick widget 插件**（适用于任何基于ukui-quick 的桌面环境）
- **为 peony-qt-desktop 开发桌面小插件**
- **为其他 UKUI 桌面应用开发插件**（如 ukui-panel、ukui-menu 等）
- **开发通用的 QML 插件**（可跨项目复用）
- **扩展桌面功能**（如日历、网速显示、系统监控、工作台等）
- **创建与桌面图标并层或浮动的 UI 组件**

时使用此技能。

## 通用性说明

### 适用项目

本技能生成的插件可用于以下项目（包括但不限于）：

1. **peony-qt-desktop** - Peony 文件管理器的桌面视图
   - 特有的 Layer/Anchors/SizePolicy 配置
   - 桌面图标布局集成
   
2. **ukui-panel** - UKUI 任务栏/面板
   - 任务栏插件开发
   - 系统托盘插件
   
3. **ukui-menu** - UKUI 开始菜单
   - 菜单项扩展
   
4. **其他 ukui-quick 应用**
   - 任何使用 ukui-quick 框架的 QML 应用

### 项目适配

在不同项目中使用生成的插件时，需要注意：

1. **安装路径配置**
   - 生成器默认使用 `/usr/share/ukui/widgets/`

2. **特定项目配置**
   - peony-qt-desktop: 使用 Layer/Anchors 等特有配置
   - 其他项目：可能只需要标准 ukui-quick 配置

3. **QML 模块导入**
   - C++ 扩展的 QML 模块需要安装到正确的 QML 导入路径
   - 默认：`/usr/lib/<arch>/qt5/qml/org/ukui/<plugin-name>/`

## 工作流程

### 1. 需求收集

首先询问用户以下信息：
- 插件名称和功能描述
- 插件的反向域名
  - `com.kylin`: 麒麟软件
  - `org.ukui`: UKUI
- 插件层级（Layer）：
  - `-1`: 位于桌面图标下方
  - `0`: 和桌面图标并存（会抢占桌面图标位置）
  - `1`: 位于桌面图标上方
- 是否需要拖拽功能（Dragable）
- 是否需要缩放功能（Resizable）
- 布局方式（SizePolicy）：
  - `0`: 根据 width 和 height 计算和存储大小
  - `1`: 根据桌面网格计算和存储大小
- 默认尺寸（SizeHint）：宽度/高度网格占用数
- 是否需要装饰（DoDecoration）
- 是否需要模糊背景（DoBlur）
- 是否需要锚点绑定（Anchors）
- **是否需要 C++ QML 扩展**：
  - 纯 QML 实现（适合简单 UI 显示类插件）
  - 需要 C++ 扩展（适合需要系统调用、复杂逻辑、高性能计算的插件）

### 2. 创建插件目录结构

信息收集完成后，根据插件的名称给项目目录命名（如果未指定名称，根据插件应用场景为插件命名），**目录名称需要符合反向域名规则**
按照符合反向域名规则的目录创建完成后，按照以下结构创建插件相关目录和文件：

```
<插件项目目录名称>/        # 使用域名反写，如org.ukui.testwidget
├── metadata.json          # 插件描述文件（包含 peony 特有配置）
├── translations/          # 多语言翻译文件目录（可选）
│   └── *.qm
├── ui/
│   └── main.qml           # 插件主入口文件
├── src/                   # C++ 源码目录（使用 C++ 扩展时需要）
│   ├── plugin.h
│   ├── plugin.cpp
│   ├── qmldir            
│   └── customclass.h/cpp # 自定义 C++ 类
├── res/                  # 资源文件目录（可选）
│   └── *.png, *.svg 等
└── CMakeLists.txt        # 构建文件
```

**说明**：
- 纯 QML 插件：只需要 `ui/main.qml`
- 带 C++ 扩展：需要 `src/` 目录存放 C++ 源码，`src/qmldir` 定义 QML 模块

### 3. 生成 metadata.json

创建包含 peony-qt-desktop 特有配置的 metadata.json 文件：

```json
{
  "Authors": [
    {
      "Name": "<作者名>",
      "Email": "<邮箱>"
    }
  ],
  "Id": "<插件项目目录名称>",
  "Icon": "<图标名称>",
  "Name": "<插件英文名称>",
  "Name[zh_CN]": "<插件中文名称>",
  "Tooltip": "<工具提示英文>",
  "Tooltip[zh_CN]": "<工具提示中文>",
  "Description": "<描述英文>",
  "Description[zh_CN]": "<描述中文>",
  "Version": "1.0",
  "Website": "https://ukui.org",
  "BugReport": "https://gitee.com/openkylin/peony/issues",
  "ShowIn": "Desktop",
  "Contents": {
    "Main": "ui/main.qml",
    "Layer": <层级值>,
    "Dragable": <true/false>,
    "Resizable": <true/false>,
    "SizePolicy": <0/1>,
    "DoDecoration": <true/false>,
    "DoBlur": <true/false>,
    "SizeHint": [<宽度>, <高度>]
    // "Anchors": [[0,0,0,0,0,0]]  // 可选，六元数组
  }
}
```

### 4. 生成 CMakeLists.txt

创建 CMake 构建文件，包含：
- 项目定义和版本号
- Qt 模块查找（Core, Gui, Quick）
- 资源文件处理
- 安装路径配置（安装到 `/usr/share/ukui/widgets/<插件项目目录名称>`）

**如果使用 C++ QML 扩展**，还需：
- 添加 QML 模块相关配置
- 编译 C++ 源码为共享库
- 注册 QML 类型
- 安装qmldir 和插件库到正确的 QML 导入路径，并且保证qmldir内容正确，使得main.qml能够正常导入插件

### 5. 生成 QML 文件

#### 5.1 main.qml（主入口）

顶级对象必须是 `WidgetItem`，导入必要的模块：

```qml
import QtQuick 2.15
import QtQuick.Layouts 1.15
import org.ukui.quick.widgets 1.0
import org.ukui.quick.items 1.0

// 如果使用 C++ 扩展，导入自定义模块
import org.example.myplugin 1.0

WidgetItem {
    id: rootWidget
    
    // 设置尺寸策略（根据 SizePolicy 选择）
    Layout.preferredWidth: parent.width
    Layout.preferredHeight: parent.height
    
    // 插件内容
    YourCustomItem {
        anchors.fill: parent
    }
}
```

#### 5.2 自定义 QML 组件

根据用户需求创建具体的 UI 组件，可使用：
- QtQuick 基础组件（Rectangle, Text, Image 等）
- ukui-quick 提供的组件和接口
- 系统主题访问接口
- 窗口系统接口
- **C++ 扩展类**（如果使用了 C++ 扩展）

#### 5.3 qmldir 文件（使用 C++ 扩展时需要）

```plain
module org.example.myplugin
plugin myplugin
```

module是main.qml中import的模块名称
plugin是c++ qml扩展库的名称，比如生成的so是libmypluin.so，对应plugin字段就是mypulgin

### 6. 生成 C++ 扩展代码（可选）

**如果用户选择需要C++ QML 扩展**，需要：

#### 6.1 创建插件类头文件 (src/plugin.h)

```cpp
#ifndef MYPLUGIN_H
#define MYPLUGIN_H

#include <QQmlExtensionPlugin>

class MyPluginClass : public QQmlExtensionPlugin
{
    Q_OBJECT
    Q_PLUGIN_METADATA(IID QQmlExtensionInterface_iid)

public:
    void registerTypes(const char *uri) override;
};

#endif // MYPLUGIN_H
```

#### 6.2 创建插件实现文件 (src/plugin.cpp)

```cpp
#include "plugin.h"
#include <QQmlEngine>

// 包含要注册的自定义类头文件
// #include "customclass.h"

void MyPluginClass::registerTypes(const char *uri)
{
    Q_ASSERT(QString(uri) == QLatin1String("org.example.myplugin"));
    
    // @uri org.example.myplugin
    qmlRegisterModule(uri, 1, 0);
    
    // 注册自定义类型到 QML
    // qmlRegisterType<CustomClass>(uri, 1, 0, "CustomClass");
}
```

#### 6.3 创建自定义 C++ 类（根据需要）

例如创建一个系统信息获取类：

**src/systeminfo.h**
```cpp
#ifndef SYSTEMINFO_H
#define SYSTEMINFO_H

#include <QObject>
#include <QString>

class SystemInfo : public QObject
{
    Q_OBJECT
    Q_PROPERTY(QString cpuUsage READ cpuUsage NOTIFY dataUpdated)
    Q_PROPERTY(QString memoryUsage READ memoryUsage NOTIFY dataUpdated)

public:
    explicit SystemInfo(QObject *parent = nullptr);
    QString cpuUsage() const;
    QString memoryUsage() const;
    
    Q_INVOKABLE void refresh();

Q_SIGNALS:
    void dataUpdated();

private:
    mutable QString m_cpuUsage;
    mutable QString m_memoryUsage;
};

#endif // SYSTEMINFO_H
```

**src/systeminfo.cpp**
```cpp
#include "systeminfo.h"
#include <QFile>
#include <QTextStream>

SystemInfo::SystemInfo(QObject *parent) : QObject(parent)
{
    refresh();
}

QString SystemInfo::cpuUsage() const
{
    return m_cpuUsage;
}

QString SystemInfo::memoryUsage() const
{
    return m_memoryUsage;
}

void SystemInfo::refresh()
{
    // 实现 CPU 和内存使用率获取逻辑
    // ...
    emit dataUpdated();
}
```

#### 6.4 更新 CMakeLists.txt

添加 C++ 扩展相关配置：

```cmake
# Plugin name from project name
set(PLUGIN_NAME ${PROJECT_NAME})

# 默认安装到/usr，不安装到/usr/local
set(CMAKE_INSTALL_PREFIX "/usr")

# 查找额外 Qt 模块
find_package(Qt${QT_VERSION_MAJOR} COMPONENTS Core Quick REQUIRED)

# 设置automoc，避免c++ qobject不编译信号槽相关定义
set(CMAKE_AUTOMOC ON)

# 创建 QML 插件库
add_library(${PLUGIN_NAME} SHARED
    src/plugin.cpp
    src/systeminfo.cpp  # 其他自定义类
)

target_link_libraries(${PLUGIN_NAME}
    PRIVATE
    Qt${QT_VERSION_MAJOR}::Core
    Qt${QT_VERSION_MAJOR}::Quick
)

# 安装 QML 模块
set(QML_INSTALL_DIR "/usr/lib/${CMAKE_LIBRARY_ARCHITECTURE}/qt5/qml/org/ukui/${PLUGIN_NAME}")

install(TARGETS ${PLUGIN_NAME}
    LIBRARY DESTINATION "${QML_INSTALL_DIR}"
)

install(FILES src/qmldir
    DESTINATION "${QML_INSTALL_DIR}"
)
```

---

### 7. 提供编译、安装和测试说明

指导用户：
1. 创建 build 目录并运行 cmake
2. 编译项目
3. 安装插件到系统目录
4. 手动更改~/.config/org.ukui/peony-qt-desktop/desktop-view.json配置，添加相关插件的id和instanceId字段(int类型，和当前已经创建的插件instanceId不重复)到widgets组（目前暂无对外接口，后续考虑提供）参考格式
```json
{
    "_views": [
        {
            "id": "qml-desktop",
            "instanceId": 0,
            "widgets": [
                {
                    "height": 168,
                    "id": "org.example.mywidget",
                    "initGridHeight": 2,
                    "initGridWidth": 3,
                    "instanceId": 8,
                    "width": 232,
                    "x": 1402,
                    "y": 188
                },
                {
                    "id": "org.ukui.test-widget",
                    "instanceId": 9
                }
            ]
        }
    ]
}
```
5. killall peony-qt-desktop，peony-qt-desktop -w -d重启桌面查看效果

## 配置说明

### peony-qt-desktop 特有配置项

| 配置项 | 类型 | 说明 | 取值 |
|--------|------|------|------|
| Layer | int | 插件层级 | -1（图标下）, 0（并存）, 1（图标上） |
| Anchors | array | 锚点配置，六元数组 | 每个元素 [0-6]，0=禁用，1-6=桌面图标布局锚点类型 |
| SizePolicy | int | 大小计算方式 | 0=像素方式，1=网格方式 |
| SizeHint | array | 默认尺寸 [宽，高] | 根据 SizePolicy 决定单位 |
| Dragable | bool | 是否可拖动 | true/false |
| Resizable | bool | 是否可缩放 | true/false |
| DoDecoration | bool | 是否需要装饰 | true/false |
| DoBlur | bool | 是否模糊背景 | true/false |

### Anchors 配置详解

Anchors 是一个六元数组，顺序为：左、中左、中右、右、上、中上、中下、下（实际为六个方向）
- 每个元素取值 0-6
- 0 表示不启用该锚点
- 1-6 对应桌面图标布局的 anchors 类型
- 建议对边角区域进行绑定，避免复杂绑定导致显示异常
- 尽量避免与 Dragable、Resizable 同时配置

## 注意事项

1. **插件 ID 唯一性**：确保插件 ID 在全局唯一，建议使用域名反写格式
2. **层级选择**：Layer=0 时会抢占桌面图标位置，需谨慎使用
3. **锚点配置**：Anchors 配置不宜过于复杂，避免绑定冲突
4. **资源配置**：使用 qrc 资源时需在 CMakeLists.txt 中正确配置
5. **翻译文件**：如有多语言需求，需按 ukui-quick 规范放置翻译文件
6. **动态配置**：运行时配置（Position, Size）由桌面框架自动管理，无需手动设置

## 参考项目

- ukui-quick-widgets: https://gitee.com/openkylin/ukui-quick-widgets

## 输出示例

成功创建插件后，应提供：
1. 完整的插件目录结构
2. 所有必要的源代码文件
3. 编译和安装说明
4. 测试建议
