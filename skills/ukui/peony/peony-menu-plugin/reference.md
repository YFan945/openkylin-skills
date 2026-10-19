# Peony 菜单插件接口参考

## 头文件

- **`menu-plugin-iface.h`**：`MenuPluginInterface`
- 父类在 Peony 开发包中（与 **`PluginInterface`** 相关头文件一致，具体以 `libpeony-dev` 为准）

## MenuPluginInterface

| 方法 | 说明 |
|------|------|
| `virtual QString testPlugin() = 0` | 文管未使用；返回任意非空/空字符串均可 |
| `virtual QList<QAction *> menuActions(Types types, const QString &uri, const QStringList &selectionUris) = 0` | 返回要插入右键菜单的 `QAction` 列表 |

### Types（触发位置）

- **`DesktopWindow`**：桌面右键
- **`DirectoryView`**：文件管理器主视图
- **`SideBar`**：侧边栏（如盘符、计算机项）；实现时常见 `types == SideBar` 且 `selectionUris` 为构造的 URI 列表

具体枚举名以 **`menu-plugin-iface.h`** 为准（部分代码使用 `MenuPluginInterface::Type::SideBar` 形式，与命名空间/枚举嵌套有关，编译以头文件为准）。

## PluginInterface（父类，须全部实现）

| 方法 | 菜单插件约定 |
|--------|----------------|
| `pluginType()` | 返回 **`PluginInterface::MenuPlugin`** |
| `name()` | 插件显示名，可用 `tr()` |
| `description()` | 简短描述 |
| `icon()` | 返回类型以头文件为准（常见为 **`const QIcon icon()`**）；可用 `QIcon::fromTheme("…")` |
| `setEnable(bool)` / `isEnable()` | 文管侧可能未完全使用；保留成员变量默认 true 即可 |

## 角标联动（可选）

若菜单操作会改变文件角标显示：

1. 实现或复用继承 **`EmblemProvider`** 的类（见 **`emblem-provider.h`**）。
2. **`EmblemProviderManager::getInstance()->registerProvider(...)`**（常在插件构造或初始化中）。
3. 数据变更后调用 `queryAsync(uri)` 或依赖文管内部查询触发刷新。

角标插件侧接口见 **`emblem-plugin-iface.h`** / **`EmblemProvider`**（与菜单插件可拆分为两个 `.so`，也可在同一工程内协作）。

## common.json 示例

```json
{
    "version": "3.2.2"
}
```

**version** 须与安装的 **Peony** 版本一致（与本仓库根目录 `common.json` 维护方式对齐）。

## 构建系统（CMake / qmake）

菜单插件的 **CMake / qmake** 工程模板、`peony-extensions` 安装路径与验证流程见同目录 [SKILL.md](SKILL.md)。协助用户搭建工程前，应先确认其使用 **CMake** 还是 **qmake**，除非对方已明确说明。

