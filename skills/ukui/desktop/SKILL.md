---
name: desktop-manager
description: UKUI 桌面（peony-qt-desktop）管理 Skill。支持：进程启停/重启/日志；GSettings 控制桌面图标自动排列、图标大小、全局排序类型；通过 org.ukui.peony.desktop 的 AI Tool（DBus Invoke）管理桌面整理功能开关、桌面分区（创建/重命名/解散/加文件/分区文件移动/分区内排序/分区面板展开或折叠/列表视图/分区位置坐标/分区尺寸设置）、查询分区列表与状态、异步任务回调；以及桌面小插件（添加/删除/列出已安装实例/列出可用插件 ID）。注意区分六类意图：1) “开启/关闭/退出桌面整理”表示启用或禁用整个桌面整理功能，使用 desktop.partition.organization.enable/disable；2) “展开/收起/折叠 id=N 的分区”表示像下拉框一样展开或折叠某个分区面板，使用 desktop.partition.set_expanded，绝不能映射到开启或关闭桌面整理；3) “把文件从分区 A 移到分区 B / 从分区移回桌面 / 从桌面移入分区”表示改变桌面整理中的分区归属，使用 desktop.partition.move_files，不是文件系统路径移动；4) “把 id=N 的分区移到坐标 (x,y) / 设置分区位置”表示调整分区窗口在桌面上的像素位置，使用 desktop.partition.set_position / get_position，不是移动文件；5) “把 id=N 的分区设置为宽高 W*H / 调整分区大小”表示设置分区窗口尺寸，使用 desktop.partition.set_size（接口入参为像素宽高，内部会按网格自适应）；6) “添加/删除桌面小插件（天气、时钟等）”表示 UKUI 桌面 Widget，使用 desktop.widget.add / remove / list / list_available，plugin_id 须先通过 list_available 或查 /usr/share/ukui/widgets 获取，与 desktop.partition.* 无关。触发场景：启停桌面、卡顿重启、开启/关闭桌面整理、自动排列、图标大小、创建/管理分区、移动文件到分区或桌面、展开/折叠指定分区面板、设置/查询分区位置、设置分区宽高、分区内排序、查询桌面整理状态、添加/删除桌面小插件、打开 peony 文件管理器。
---

# Desktop Manager

管理 UKUI 桌面进程（`peony-qt-desktop`），并通过 **GSettings** 与 **AI Tool DBus** 控制桌面整理、分区、布局相关能力。

> **重要：** 分区与整理相关操作请优先使用 **`org.ukui.peony.desktop`** 的 `Invoke` / `InvokeAsync`，不要调用 `org.ukui.peony` 上已不存在的 `CreatePartition` / `SelectAll` / `SetSortOrder`（旧文档有误）。

---

## 能力分层（Agent 选型）

| 层级 | 入口 | 适用场景 |
|------|------|----------|
| 进程 | shell (`peony-qt-desktop` / `pkill`) | 桌面未运行、崩溃重启 |
| GSettings | `gsettings set/get org.ukui.peony.settings …` | 自动排列、图标大小、**仅改配置项**时可用 |
| AI Tool DBus | `org.ukui.peony.desktop` → `Invoke` | **分区 CRUD、分区内排序、整理开关（含 widget 生命周期）、查询分区；桌面小插件增删查** |
| 文件管理器 | `peony` / `org.freedesktop.FileManager1` | 打开文件夹/文件（非本 Skill 重点） |
| 遗留安全 DBus | `org.ukui.peony` | 仅安全配置路径、黑白名单等，**无分区接口** |

**推荐原则：**

- 需要 **创建/重命名/解散分区、移动文件到分区或桌面、查分区列表** → 必须用 **AI Tool DBus**（`desktop.partition.*`）
- 需要 **添加/删除桌面小插件（天气、时钟、图片等 UKUI Widget）** → 用 `desktop.widget.add` / `remove`；**plugin_id 未知时先** `desktop.widget.list_available`
- 需要 **开启/关闭桌面整理且生效到界面** → 用 `desktop.partition.organization.enable/disable`，不要只写 GSettings
- 需要 **展开/收起/折叠某个分区** → 用 `desktop.partition.set_expanded`，这是分区面板的下拉式展开/折叠，**不是**开启或关闭桌面整理
- 需要 **设置/查询某个分区在桌面上的位置（x,y 像素坐标）** → 用 `desktop.partition.set_position` / `get_position`
- 需要 **设置某个分区的宽高（W,H）** → 用 `desktop.partition.set_size`（输入像素，内部按网格自适应）
- 需要 **桌面→分区、分区→分区、分区→桌面** → 用 `desktop.partition.move_files`，`to_instance_id=-1` 表示移回桌面
- 仅需 **图标自动排列 / 缩放级别** → GSettings 即可
- 全局桌面排序类型 → GSettings；**某个分区内的排序** → `desktop.partition.sort`

### 意图消歧：整理开关 vs 分区面板展开/折叠

这两个能力容易混淆，Agent 必须按关键词和参数区分：

| 用户意图 | 典型说法 | 正确 Tool | 不要调用 |
|----------|----------|-----------|----------|
| 启用整个桌面整理功能 | 开启桌面整理、打开桌面整理、启用整理工具 | `desktop.partition.organization.enable` | `desktop.partition.set_expanded` |
| 禁用整个桌面整理功能 | 关闭桌面整理、退出桌面整理、停止桌面整理 | `desktop.partition.organization.disable` | `desktop.partition.set_expanded` |
| 展开某个分区面板 | 展开 id 为 1 的分区、展开 1 号分区、把分区 1 展开 | `desktop.partition.set_expanded`，`expanded=true` | `desktop.partition.organization.enable` |
| 折叠/收起某个分区面板 | 收起 id 为 1 的分区、折叠 1 号分区、把分区 1 收起来 | `desktop.partition.set_expanded`，`expanded=false` | `desktop.partition.organization.disable` |

判断规则：

- 句子里出现明确 `id` / `instance_id` / “某个分区” / “1 号分区”时，优先判断为 **单个分区面板操作**。
- “收起分区”“折叠分区”只改变该分区面板的展开状态，不会退出桌面整理。
- 只有用户明确说“关闭桌面整理”“退出桌面整理”“停止整理功能”时，才调用 `desktop.partition.organization.disable`。
- 只有用户明确说“开启桌面整理”“打开整理工具”“启用桌面整理”时，才调用 `desktop.partition.organization.enable`。

### 意图消歧：分区文件移动 vs 文件系统移动

`desktop.partition.move_files` 只改变桌面整理中的分区归属（metadata），不移动真实文件路径。它适用于“文件在桌面整理分区之间移动”。

| 用户意图 | 典型说法 | 正确 Tool | 参数要点 |
|----------|----------|-----------|----------|
| 桌面文件放入分区 | 把桌面 11.wps 放到 id=2 的分区 | `desktop.partition.move_files` | `from_instance_id=-1`, `to_instance_id=2` |
| 分区间移动 | 把分区 1 的 11.wps 移到分区 2 | `desktop.partition.move_files` | `from_instance_id=1`, `to_instance_id=2` |
| 分区文件移回桌面 | 把分区 1 的 11.wps 移回桌面 | `desktop.partition.move_files` | `from_instance_id=1`, `to_instance_id=-1` |
| 真实路径移动/复制/重命名 | 把文件从 A 文件夹移动到 B 文件夹、复制到 U 盘、改文件名 | 暂无 `desktop.file.*`；不要用 partition tool | 需要文件操作 Tool 或 peony 文件操作能力 |

判断规则：

- 句子里出现“分区 id / 分区 1 / 分区 2 / 移回桌面”等桌面整理语义时，用 `desktop.partition.move_files`。
- 句子里出现真实目录路径（例如 `/home/user/Downloads`、U 盘路径、文件夹 A 到文件夹 B）时，不要用 `desktop.partition.move_files`。
- `desktop.partition.add_files` 只是历史兼容快捷方式，语义等价于“桌面 → 分区”；新任务优先用 `desktop.partition.move_files`。

### 意图消歧：分区位置 vs 文件移动 vs 面板展开

| 用户意图 | 典型说法 | 正确 Tool | 不要调用 |
|----------|----------|-----------|----------|
| 设置分区窗口坐标 | 把 id 为 1 的分区位置设为 x=100,y=100；把 1 号分区移到左上角 (50,80) | `desktop.partition.set_position` | `move_files`、`set_expanded` |
| 查询分区窗口坐标 | 1 号分区现在在哪；分区 3 的 x y 坐标 | `desktop.partition.get_position` 或 `get`/`list`（含 x,y 时） | `move_files` |
| 移动分区内文件 | 把分区 1 的 a.pdf 移到分区 2 | `desktop.partition.move_files` | `set_position` |
| 展开/折叠分区面板 | 收起 1 号分区、展开分区 2 | `desktop.partition.set_expanded` | `set_position` |

判断规则：

- 用户提到 **x、y、坐标、位置、移到屏幕某处、左上角** 且对象是 **分区本身（instance_id）** → `set_position` / `get_position`。
- 用户提到 **文件、uri、移入分区、移回桌面** → `move_files`，与分区窗口坐标无关。
- 坐标单位为 **屏幕可见像素**，原点在对应显示器桌面区域的 **左上角**（与用户看到的分区位置一致）；`x`、`y` 均须 **≥ 0**。读写均通过 `widgetItem->mapToItem(rootItem)`（与 `getCurrentWidgetUsedRects` 一致），**不是** widget 配置里的 raw `x`/`y`；`x` 小=靠左，`x` 大=靠右。

### 意图消歧：分区尺寸 vs 分区位置

| 用户意图 | 典型说法 | 正确 Tool | 不要调用 |
|----------|----------|-----------|----------|
| 设置分区宽高 | 把 id=1 的分区设为 200x200；调整 3 号分区大小到 300*220 | `desktop.partition.set_size` | `set_position`、`move_files` |
| 设置分区坐标 | 把 id=1 的分区移到 x=100,y=100 | `desktop.partition.set_position` | `set_size` |

判断规则：

- 用户提到 **宽、高、尺寸、大小、200x200、300*220** 且对象是分区本身时，调用 `desktop.partition.set_size`。
- 用户提到 **x、y、坐标、位置、左上角** 时，调用 `desktop.partition.set_position` / `get_position`。
- `set_size` 接口按像素接收 `width`/`height`，内部会转换为网格规格并自动对齐，返回值中可能出现 `size_adjusted=true`。

### 意图消歧：桌面小插件 vs 桌面整理分区

| 用户意图 | 典型说法 | 正确 Tool | 不要调用 |
|----------|----------|-----------|----------|
| 添加天气/时钟等桌面插件 | 添加天气插件、在桌面加个小部件 | `desktop.widget.add`，`plugin_id` 必填 | `desktop.partition.create` |
| 删除某个桌面插件实例 | 删掉桌面上的天气、移除 instance_id=5 的插件 | `desktop.widget.remove`，`instance_id` 必填 | `desktop.partition.disband`（仅用于整理分区） |
| 查有哪些插件可装 | 系统里有哪些桌面插件、天气插件 ID 是什么 | `desktop.widget.list_available` | 直接猜 plugin_id |
| 查桌面上已有哪些插件 | 桌面现在有哪些小插件 | `desktop.widget.list` | `desktop.partition.list`（那是整理分区） |
| 解散整理分区 | 解散 3 号分区、删除分区 | `desktop.partition.disband` | `desktop.widget.remove` |

判断规则：

- 用户说的是 **天气、时钟、日历、图片挂件、UKUI Widget、桌面小插件** → `desktop.widget.*`。
- 用户说的是 **分区、整理、把文件收进分区** → `desktop.partition.*`。
- `desktop-organization-tool`（整理分区）**不能**用 `desktop.widget.remove` 删除，须用 `desktop.partition.disband`。
- **plugin_id** 是插件包目录名（如 `org.ukui.desktop-clock-widget`），与 **instance_id**（桌面上某一实例的运行 ID）不同；添加成功后返回 `instance_id`，删除时用该值。

**插件 ID 来源：** 仅调用 `desktop.widget.list_available`（已与 UI「插件管理器」对齐过滤）。**不要**把 `/usr/share/ukui/widgets` 下所有子目录都当作可添加插件——须满足 `metadata.json` 的 `ShowIn` 含 Desktop，且 `Contents.ShowInManager` 为 `true`（兼容旧字段 `ManagerVisible`）；面板/快捷方式等未标记的目录不会出现在列表中。

**前置条件：** `peony-qt-desktop` 已运行，且用户图形会话可用（DBus session bus）。

```bash
ps aux | grep "[p]eony-qt-desktop"
```

---

## 一、进程管理

### 开启桌面

```bash
nohup peony-qt-desktop -w -d > /tmp/peony.log 2>&1 &
```

### 退出桌面

```bash
pkill -f "peony-qt-desktop"
```

### 重启桌面

```bash
pkill -f "peony-qt-desktop"
sleep 1
nohup peony-qt-desktop -w -d > /tmp/peony.log 2>&1 &
```

### 查看状态 / 日志

```bash
ps aux | grep "[p]eony-qt-desktop"
tail -f /tmp/peony.log
```

### 打开文件管理器

```bash
peony &
```

---

## 二、GSettings（配置项，不经过分区 Service）

Schema：`org.ukui.peony.settings`

### 桌面整理功能开关（仅配置，不保证 widget 状态）

> 若需完整启用/禁用整理工具 UI，请用 [三、AI Tool](#三ai-tool-dbus) 中的 `desktop.partition.organization.enable` / `disable`。

```bash
# 开启（仅 GSettings）
gsettings set org.ukui.peony.settings desktop-use-auto-origanization true
# 关闭
gsettings set org.ukui.peony.settings desktop-use-auto-origanization false
# 查询
gsettings get org.ukui.peony.settings desktop-use-auto-origanization
```

### 桌面图标自动排列

```bash
gsettings set org.ukui.peony.settings desktop-use-auto-layout true
gsettings set org.ukui.peony.settings desktop-use-auto-layout false
gsettings get org.ukui.peony.settings desktop-use-auto-layout
```

### 桌面图标大小（zoom level 1–4）

| 尺寸 | 值 |
|------|-----|
| small | 1 |
| normal | 2 |
| large | 3 |
| huge | 4 |

```bash
gsettings set org.ukui.peony.settings default-desktop-zoom-level 2
gsettings get org.ukui.peony.settings default-desktop-zoom-level
```

### 全局桌面排序类型（非分区内）

| sort_type | 含义 |
|-----------|------|
| 0 | 名称 |
| 1 | 修改时间 |
| 2 | 文件类型 |
| 3 | 文件大小 |

```bash
gsettings set org.ukui.peony.settings last-desktop-sort-order 0
gsettings get org.ukui.peony.settings last-desktop-sort-order
```

---

## 三、AI Tool DBus

桌面分区能力由 `peony-qt-desktop` 内 **AI Tool Layer** 暴露（封装 `DesktopOrganizationManager`，无重复业务逻辑）。

| 项 | 值 |
|----|-----|
| 服务名 | `org.ukui.peony.desktop` |
| 对象路径 | `/org/ukui/peony/desktop/partition` |
| 接口 | `org.ukui.peony.desktop.partition` |

### DBus 方法

| 方法 | 说明 |
|------|------|
| `Invoke(tool, requestId, argsJson, optionsJson)` | 同步执行，返回 JSON 字符串 |
| `InvokeAsync(...)` | 异步执行，立即返回 `pending` + `job_id` |
| `GetJob(jobId)` | 查询异步任务结果 |
| `ListTools(prefix)` | 列出 tool，`prefix` 如 `desktop.partition.` 或 `desktop.widget.` |

### 信号

| 信号 | 说明 |
|------|------|
| `JobFinished(jobId, responseJson)` | 异步任务完成 |

### 统一返回 JSON

```json
{
  "success": true,
  "error": null,
  "request_id": "req-001",
  "job_id": null,
  "status": "completed",
  "data": {},
  "meta": { "api_version": "1.0" }
}
```

失败时 `success: false`，`error.code` / `error.message` / `error.details` 有值。  
异步受理时 `status: "pending"`，并带 `job_id`，用 `GetJob` 或监听 `JobFinished`。

### 通用调用脚本（推荐）

将下列脚本保存为 `peony-desktop-tool`（或内联执行），Agent **优先用此脚本**，避免手写 `dbus-send` 转义错误。

```bash
#!/bin/bash
# 用法:
#   peony-desktop-tool <tool> [args_json] [request_id]
#   peony-desktop-tool --async <tool> [args_json] [request_id]
#   peony-desktop-tool --job <job_id>
#   peony-desktop-tool --list [prefix]
#
# 示例:
#   peony-desktop-tool desktop.partition.list
#   peony-desktop-tool desktop.partition.create '{"uris":["file:///home/user/Desktop/a.pdf"],"name":"工作"}'
#   peony-desktop-tool desktop.widget.list_available
#   peony-desktop-tool desktop.widget.add '{"plugin_id":"org.ukui.desktop-clock-widget"}'
#   peony-desktop-tool desktop.widget.remove '{"instance_id":5}'
#   peony-desktop-tool --async desktop.partition.disband '{"instance_id":3}'
#   peony-desktop-tool --job job-1710000000-1

set -euo pipefail

SERVICE=org.ukui.peony.desktop
PATH_DBUS=/org/ukui/peony/desktop/partition
IFACE=org.ukui.peony.desktop.partition

if [[ "${1:-}" == "--list" ]]; then
  prefix="${2:-}"
  dbus-send --session --print-reply --dest="$SERVICE" "$PATH_DBUS" \
    "$IFACE.ListTools" string:"$prefix" | grep -oP '(?<=").*?(?=")' | tail -1
  exit 0
fi

if [[ "${1:-}" == "--job" ]]; then
  job_id="${2:?job_id required}"
  dbus-send --session --print-reply --dest="$SERVICE" "$PATH_DBUS" \
    "$IFACE.GetJob" string:"$job_id" | grep -oP '(?<=").*?(?=")' | tail -1
  exit 0
fi

async=0
if [[ "${1:-}" == "--async" ]]; then
  async=1
  shift
fi

tool="${1:?tool name required}"
args_json="${2:-{}}"
request_id="${3:-req-$(date +%s)}"
options_json="{}"

method=Invoke
[[ "$async" -eq 1 ]] && method=InvokeAsync

raw=$(dbus-send --session --print-reply --dest="$SERVICE" "$PATH_DBUS" \
  "$IFACE.$method" \
  string:"$tool" string:"$request_id" string:"$args_json" string:"$options_json" \
  2>/dev/null | grep -oP '(?<=").*?(?=")' | tail -1)

echo "$raw"

# 若是 async，可选：轮询直到完成（最多 30s）
if [[ "$async" -eq 1 ]]; then
  job_id=$(echo "$raw" | python3 -c "import sys,json; d=json.load(sys.stdin); print(d.get('job_id') or '')" 2>/dev/null || true)
  if [[ -n "$job_id" ]]; then
  for i in $(seq 1 30); do
    sleep 1
    status=$(dbus-send --session --print-reply --dest="$SERVICE" "$PATH_DBUS" \
      "$IFACE.GetJob" string:"$job_id" 2>/dev/null | grep -oP '(?<=").*?(?=")' | tail -1)
    st=$(echo "$status" | python3 -c "import sys,json; print(json.load(sys.stdin).get('status',''))" 2>/dev/null || echo "")
    [[ "$st" == "completed" || "$st" == "failed" ]] && echo "$status" && exit 0
  done
  fi
fi
```

### 路径 → file:// URI 辅助

分区相关 `uris` **必须是 `file://` URI**（非裸路径）。

```bash
# 单文件
python3 -c "import sys; from pathlib import Path; print(Path(sys.argv[1]).resolve().as_uri())" "/home/user/桌面/foo.pdf"

# 多文件拼 JSON 数组（示例）
paths=("/home/user/桌面/a.pdf" "/home/user/桌面/b.doc")
uris_json=$(python3 <<'PY'
import json, sys
from pathlib import Path
print(json.dumps([Path(p).resolve().as_uri() for p in sys.argv[1:]]))
PY
"${paths[@]}")
```

---

## 四、Tool 清单与参数

通过 `ListTools` 或下表调用。`request_id` 建议每次请求唯一，便于日志关联。

### 查询类（宜同步 `Invoke`）

| Tool | args | data 说明 |
|------|------|-----------|
| `desktop.partition.list` | `{}` | `partitions[]`：instance_id, screen_id, name, organization_type, is_manual, is_list_mode, is_expanded, uris；若已配置位置则含 `x`, `y` |
| `desktop.partition.get` | `instance_id` | 单个分区对象（同上，含可选 `x`, `y`） |
| `desktop.partition.get_position` | `instance_id` | `instance_id`, `x`, `y` |
| `desktop.partition.get_expanded` | `instance_id` | `expanded` |
| `desktop.partition.get_list_mode` | `instance_id` | `list_mode` |
| `desktop.partition.organization.status` | `{}` | `gsettings_enabled`, `config_exists`, `partitions` |

**organization_type 枚举：**

| 值 | 含义 |
|----|------|
| 0 | 按应用（自动类） |
| 1 | 按目录（自动类） |
| 2 | 按文件（自动类） |
| 3 | 其他 / 手动新建（`create` 走此类） |

### 整理开关（宜 `InvokeAsync`）

| Tool | args | 说明 |
|------|------|------|
| `desktop.partition.organization.enable` | `{}` | 写 GSettings + 触发与 UI 相同的整理启用链路 |
| `desktop.partition.organization.disable` | `{}` | 关闭整理并恢复桌面元数据 |

### 分区写操作（宜 `InvokeAsync`）

| Tool | args | 说明 |
|------|------|------|
| `desktop.partition.create` | `uris?`, `name?` | 空白分区：`{}`；带文件：`uris` 数组；可选 `name` |
| `desktop.partition.rename` | `instance_id`, `new_name` | 重命名分区 |
| `desktop.partition.disband` | `instance_id` | 解散分区 |
| `desktop.partition.add_files` | `instance_id`, `uris` | 历史兼容：文件加入已有分区；新任务优先用 `move_files` |
| `desktop.partition.move_files` | `from_instance_id?`, `to_instance_id`, `uris` | 移动文件的分区归属；`-1` 表示桌面 |
| `desktop.partition.sort` | `instance_id`, `sort_type`, `sort_order` | 分区内排序；sort_type 0–3 同全局；sort_order 0=升序 1=降序 |
| `desktop.partition.set_expanded` | `instance_id`, `expanded`, `init_height?` | 展开/折叠单个分区面板；类似下拉框展开/收起，不是桌面整理开关 |
| `desktop.partition.set_list_mode` | `instance_id`, `list_mode` | 列表/图标视图 |
| `desktop.partition.update_view` | `instance_id` | 刷新分区视图 |
| `desktop.partition.set_position` | `instance_id`, `x`, `y` | 设置分区在屏幕上的可见位置（左上角为原点） |
| `desktop.partition.get_position` | `instance_id` | 读取分区屏幕可见坐标 `x`, `y` |
| `desktop.partition.set_size` | `instance_id`, `width`, `height` | 设置分区尺寸（入参像素；内部按网格换算并吸附） |

**`set_position` 参数说明：**

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `instance_id` | int | 是 | 分区实例 ID，须 ≥ 0 且分区存在 |
| `x` | int | 是 | 距桌面区域左边缘的像素，≥ 0；`(0,0)` 为左上角 |
| `y` | int | 是 | 距桌面区域上边缘的像素，≥ 0 |

成功时 `data` 返回：

| 字段 | 说明 |
|------|------|
| `x`, `y` | 最终屏幕可见坐标（若发生碰撞避让可能与请求不同） |
| `requested_x`, `requested_y` | 请求的坐标 |
| `position_adjusted` | `true` 表示因与其它分区重叠等原因已自动挪开 |

`set_position` 与手动拖拽共用碰撞检测（`adjustIntersectedItem` / `layoutAddedWidgetItem`），**不会**与其它分区叠在一起；若目标点被占用，会就近避让，仍失败则排到空闲位。

**`set_size` 参数说明：**

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `instance_id` | int | 是 | 分区实例 ID，须 ≥ 0 且分区存在 |
| `width` | int | 是 | 期望宽度（像素），须 > 0 |
| `height` | int | 是 | 期望高度（像素），须 > 0 |

成功时 `data` 常见字段：

| 字段 | 说明 |
|------|------|
| `requested_width`, `requested_height` | 请求的像素宽高 |
| `grid_width`, `grid_height` | 内部换算后的网格宽高 |
| `width`, `height` | 最终生效像素宽高 |
| `size_adjusted` | `true` 表示因网格吸附等原因最终尺寸与请求不同 |

### 桌面小插件（宜同步 `Invoke`）

与 UI「插件管理器」一致：添加走 `PlatformWindow::addWidgetFromVariant`（自动找空位、防重叠）；删除走 `DesktopWidgetsManager::removeWidget`。

| Tool | args | 说明 |
|------|------|------|
| `desktop.widget.list_available` | `{}` | 本机**可经管理器/AI 添加**的桌面插件（已过滤：`ShowIn` Desktop + `Contents.ShowInManager==true`）；`data.widgets[]` 含 `plugin_id`、可选 `name` |
| `desktop.widget.list` | `{}` | 当前桌面已添加的实例；`data.widgets[]` 含 `instance_id`, `plugin_id`, `screen_id`, 可选 `variant_id` |
| `desktop.widget.add` | `plugin_id`, `screen_id?`, `variant?` | 添加插件；默认 `screen_id=0`（主屏）；`variant` 为可选 JSON 对象（尺寸变体等，与插件管理器卡片一致） |
| `desktop.widget.remove` | `instance_id`, `screen_id?` | 删除指定实例；`screen_id` 可选，省略时全局查找实例 |

**`desktop.widget.add` 参数说明：**

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `plugin_id` | string | 是 | 插件 ID，须出现在 `list_available` 中，例如 `org.ukui.desktop-clock-widget` |
| `screen_id` | int | 否 | 目标屏幕 ID，默认 `0`（主屏） |
| `variant` | object | 否 | 插件变体配置（如 `sizeHint`、`desktopSize`、`fixedResizable`、`id` 等），一般留空即可 |

成功时 `data` 常见字段：

| 字段 | 说明 |
|------|------|
| `instance_id` | 新实例 ID（删除时用） |
| `plugin_id` | 已添加的插件 ID |
| `screen_id` | 实际落到的屏幕 ID |
| `widgets` | 添加/删除后的全量桌面插件列表（同 `list`） |

**`desktop.widget.remove` 限制：** `plugin_id` 为 `desktop-organization-tool` 的实例（桌面整理分区）不可删除，应返回 `WIDGET_NOT_REMOVABLE`，须改用 `desktop.partition.disband`。

### 任务查询

| Tool | args |
|------|------|
| `desktop.job.get` | `job_id` |

或直接调用 DBus `GetJob(job_id)`。

---

## 五、常用操作示例

### 1. 列出所有分区

```bash
peony-desktop-tool desktop.partition.list
```

等价 `dbus-send`：

```bash
dbus-send --session --print-reply \
  --dest=org.ukui.peony.desktop \
  /org/ukui/peony/desktop/partition \
  org.ukui.peony.desktop.partition.Invoke \
  string:"desktop.partition.list" \
  string:"req-list-1" \
  string:"{}" \
  string:"{}"
```

### 2. 开启桌面整理（推荐）

```bash
peony-desktop-tool desktop.partition.organization.enable
```

### 3. 关闭桌面整理

```bash
peony-desktop-tool desktop.partition.organization.disable
```

### 4. 查询整理与分区状态

```bash
peony-desktop-tool desktop.partition.organization.status
```

### 5. 创建空白分区

```bash
peony-desktop-tool desktop.partition.create '{}'
```

### 6. 创建分区并放入文件、命名

```bash
peony-desktop-tool desktop.partition.create \
  '{"uris":["file:///home/kylin/Desktop/report.pdf"],"name":"工作"}' \
  req-create-1
```

### 7. 异步解散分区

```bash
peony-desktop-tool --async desktop.partition.disband '{"instance_id":3}'
```

### 8. 分区内按修改时间降序排序

```bash
peony-desktop-tool desktop.partition.sort \
  '{"instance_id":3,"sort_type":1,"sort_order":1}'
```

### 9. 展开或折叠指定分区面板

> 这是单个分区面板的展开/折叠，类似下拉框；不要理解为开启/关闭桌面整理。

```bash
# 展开 id=1 的分区面板
peony-desktop-tool desktop.partition.set_expanded \
  '{"instance_id":1,"expanded":true}'

# 折叠/收起 id=1 的分区面板
peony-desktop-tool desktop.partition.set_expanded \
  '{"instance_id":1,"expanded":false}'
```

### 10. 移动文件到分区、分区之间移动、移回桌面

> 这是桌面整理中的“分区归属移动”，不会改变文件真实路径。

```bash
# 桌面 -> 分区 2
peony-desktop-tool desktop.partition.move_files \
  '{"from_instance_id":-1,"to_instance_id":2,"uris":["file:///home/user/Desktop/11.wps"]}'

# 分区 1 -> 分区 2
peony-desktop-tool desktop.partition.move_files \
  '{"from_instance_id":1,"to_instance_id":2,"uris":["file:///home/user/Desktop/11.wps"]}'

# 分区 1 -> 桌面
peony-desktop-tool desktop.partition.move_files \
  '{"from_instance_id":1,"to_instance_id":-1,"uris":["file:///home/user/Desktop/11.wps"]}'
```

### 11. 设置分区位置（像素坐标）

> 调整的是 **分区窗口** 在桌面上的位置，不是移动分区内的文件。

```bash
# 将 id=1 的分区移到 (100, 100)
peony-desktop-tool desktop.partition.set_position \
  '{"instance_id":1,"x":100,"y":100}'

# 查询 id=1 的分区位置
peony-desktop-tool desktop.partition.get_position \
  '{"instance_id":1}'
```

等价 `dbus-send`（设置位置）：

```bash
dbus-send --session --print-reply \
  --dest=org.ukui.peony.desktop \
  /org/ukui/peony/desktop/partition \
  org.ukui.peony.desktop.partition.Invoke \
  string:"desktop.partition.set_position" \
  string:"req-pos-1" \
  string:'{"instance_id":1,"x":100,"y":100}' \
  string:"{}"
```

### 12. 监听异步完成（可选）

```bash
dbus-monitor --session "interface='org.ukui.peony.desktop.partition',member='JobFinished'"
```

### 13. 设置分区尺寸（像素输入，内部网格自适应）

> 调整的是 **分区窗口尺寸**，不是分区位置、也不是文件归属移动。

```bash
# 将 id=1 的分区设置为 200x200 像素（内部会换算网格）
peony-desktop-tool desktop.partition.set_size \
  '{"instance_id":1,"width":200,"height":200}'
```

### 14. 列出可安装的桌面小插件（查 plugin_id）

```bash
peony-desktop-tool desktop.widget.list_available
```

返回列表与 Peony「桌面小插件管理」一致，通常仅含时钟、图片挂件等；**勿**用 `ls /usr/share/ukui/widgets` 全量目录代替本接口。

### 15. 列出桌面上已有的小插件实例

```bash
peony-desktop-tool desktop.widget.list
```

返回每条含 `instance_id`（删除时用）、`plugin_id`、`screen_id`。

### 16. 添加桌面小插件（如时钟）

> 先 `list_available` 确认 `plugin_id`；天气类插件以系统实际安装包为准，本机若无则列表中不会出现。

```bash
# 添加时钟插件到主屏（示例 plugin_id，以 list_available 为准）
peony-desktop-tool desktop.widget.add \
  '{"plugin_id":"org.ukui.desktop-clock-widget"}'

# 指定屏幕（多屏）
peony-desktop-tool desktop.widget.add \
  '{"plugin_id":"org.ukui.desktop-image-widget","screen_id":0}'
```

### 17. 删除桌面小插件实例

```bash
# 先 list 得到 instance_id，再删除（示例 id=5）
peony-desktop-tool desktop.widget.remove '{"instance_id":5}'
```

> **不要**用此接口删除整理分区（`desktop-organization-tool`），应使用 `desktop.partition.disband`。

---

## 六、错误码（Agent 处理参考）

| error.code | 含义 | 建议 |
|------------|------|------|
| `UNKNOWN_TOOL` | tool 名错误 | `ListTools desktop.partition.` |
| `INVALID_JSON` | args 非合法 JSON | 检查引号与转义 |
| `INVALID_INSTANCE_ID` | 分区不存在 | 先 `desktop.partition.list` |
| `INVALID_URIS` | 非 file:// 或格式错误 | 用 Path.as_uri() 转换 |
| `INVALID_NAME` | 名称为空 | 提供非空 `new_name` / `name` |
| `INVALID_SORT_TYPE` | sort_type 非 0–3 | 查表 |
| `INVALID_SORT_ORDER` | sort_order 非 0/1 | 0 升序 1 降序 |
| `INVALID_ARGUMENT` | 缺少 `x`/`y` 或坐标为负数 | `set_position` 须同时提供非负 `x`、`y` |
| `INVALID_ARGUMENT` | 缺少 `width`/`height` 或尺寸 ≤ 0 | `set_size` 须同时提供正整数 `width`、`height` |
| `PARTITION_NOT_FOUND` | 分区 widget 未找到 | 先 `list` 确认 `instance_id` 与整理已开启 |
| `JOB_NOT_FOUND` | job_id 无效 | 检查异步是否过期 |
| `INVALID_PLUGIN_ID` | `plugin_id` 为空 | `desktop.widget.add` 须提供非空 `plugin_id` |
| `PLUGIN_NOT_FOUND` | 插件不存在或未标记可添加 | 仅使用 `desktop.widget.list_available` 中的 `plugin_id`（需 `ShowInManager: true`） |
| `ADD_WIDGET_FAILED` | 加载失败或无空位 | 桌面区域已满或插件损坏 |
| `WIDGET_NOT_FOUND` | `instance_id` 不存在 | 先 `desktop.widget.list` |
| `WIDGET_NOT_REMOVABLE` | 试图删除整理分区 | 改用 `desktop.partition.disband` |
| `NO_DESKTOP_WINDOW` | 目标屏幕无桌面窗口 | 确认 `peony-qt-desktop` 与 `screen_id` |

---

## 七、遗留 DBus：`org.ukui.peony`（勿用于分区）

服务 `org.ukui.peony`，路径 `/org/ukui/peony`，**仅安全/WPS 相关**，例如：

| 方法 | 用途 |
|------|------|
| `GetSecurityConfigPath` | 安全配置文件路径 |
| `ReloadSecurityConfig` | 重载安全配置 |
| `getBlackAndWhiteModel` | 黑白名单模式 |

**不存在** `CreatePartition`、`SelectAll`、`SetSortOrder`——旧 Skill 中相关段落已废弃。

打开文件/文件夹请用 `org.freedesktop.FileManager1`（`peony` 实现）或命令 `peony /path`。

---

## 八、Agent 工作流建议

### 用户：「帮我把桌面这几个文件收到一个分区叫项目」

1. 确认 `peony-qt-desktop` 运行中  
2. 若未开整理：`desktop.partition.organization.enable`  
3. 路径转 `file://` URI 数组  
4. `desktop.partition.create` 带 `uris` + `name`  
5. `desktop.partition.list` 核对 `instance_id` 与 `uris`

### 用户：「解散 3 号分区」

1. `desktop.partition.list` 确认 `instance_id`  
2. `InvokeAsync` + `desktop.partition.disband`  
3. `GetJob` 或 `JobFinished` 确认 `success`

### 用户：「桌面图标太挤，自动排列一下」

```bash
gsettings set org.ukui.peony.settings desktop-use-auto-layout true
```

（不涉及分区 Tool。）

### 用户：「收起 1 号分区」或「展开 id 为 1 的分区」

这是 **分区面板展开/折叠**，不是整理功能开关：

```bash
# 收起
peony-desktop-tool desktop.partition.set_expanded '{"instance_id":1,"expanded":false}'

# 展开
peony-desktop-tool desktop.partition.set_expanded '{"instance_id":1,"expanded":true}'
```

### 用户：「把分区 1 的 11.wps 移到分区 2」或「把分区文件移回桌面」

这是 **桌面整理分区归属移动**，不是文件系统移动：

```bash
# 分区 1 -> 分区 2
peony-desktop-tool desktop.partition.move_files \
  '{"from_instance_id":1,"to_instance_id":2,"uris":["file:///home/user/Desktop/11.wps"]}'

# 分区 1 -> 桌面
peony-desktop-tool desktop.partition.move_files \
  '{"from_instance_id":1,"to_instance_id":-1,"uris":["file:///home/user/Desktop/11.wps"]}'
```

### 用户：「帮我把 id 为 1 的分区位置坐标设置为 x 100，y 100」

这是 **分区窗口位置**，不是文件移动、也不是展开/折叠：

1. `desktop.partition.list` 或 `get` 确认 `instance_id=1` 存在（可选查看当前 `x`,`y`）
2. `desktop.partition.set_position`：`{"instance_id":1,"x":100,"y":100}`
3. 可选 `get_position` 核对返回值

```bash
peony-desktop-tool desktop.partition.set_position \
  '{"instance_id":1,"x":100,"y":100}'
```

### 用户：「1 号分区现在在什么位置？」

```bash
peony-desktop-tool desktop.partition.get_position '{"instance_id":1}'
```

### 用户：「帮我把 id 为 1 的分区设置成 200x200」

这是 **分区尺寸设置**，不是位置坐标：

1. `desktop.partition.list` 或 `get` 确认 `instance_id=1` 存在  
2. 调用 `desktop.partition.set_size`：`{"instance_id":1,"width":200,"height":200}`  
3. 读取返回中的 `width/height` 与 `size_adjusted`，确认最终生效尺寸（可能因网格吸附有微调）

```bash
peony-desktop-tool desktop.partition.set_size \
  '{"instance_id":1,"width":200,"height":200}'
```

### 用户：「帮我在桌面添加天气插件」或「加一个时钟小部件」

这是 **桌面小插件**，不是整理分区：

1. 确认 `peony-qt-desktop` 运行中  
2. `desktop.widget.list_available` 查找 `plugin_id`（天气类以系统实际包名为准，若无则说明未安装）  
3. `desktop.widget.add`：`{"plugin_id":"<从列表取得的 ID>"}`  
4. `desktop.widget.list` 核对返回的 `instance_id`

```bash
peony-desktop-tool desktop.widget.list_available
peony-desktop-tool desktop.widget.add '{"plugin_id":"org.ukui.desktop-clock-widget"}'
```

### 用户：「删掉桌面上的天气/时钟插件」

1. `desktop.widget.list` 找到对应 `instance_id`（勿与分区 `instance_id` 混淆）  
2. `desktop.widget.remove`：`{"instance_id":N}`

```bash
peony-desktop-tool desktop.widget.list
peony-desktop-tool desktop.widget.remove '{"instance_id":5}'
```

---

## 九、注意事项

- 所有 AI Tool 调用依赖 **session bus** 与已运行的 **peony-qt-desktop**
- `CreatePartition` 等操作依赖当前光标所在屏幕（与现有桌面逻辑一致）；多屏环境建议先 `list` 确认 `screen_id`
- `desktop.partition.move_files` 只改变分区归属，不移动文件真实路径；真实复制/移动/重命名需要文件操作 Tool
- `desktop.partition.set_position` 只改变分区 **窗口** 的屏幕位置，不移动分区内文件；多屏时分区绑定在对应 `screen_id` 的桌面上；API 的 `x`/`y` 为屏幕可见坐标（左上角原点），勿与内部 widget 配置 raw 值混用
- `desktop.partition.set_size` 只改变分区 **窗口尺寸**，不改变分区归属与文件路径；入参为像素尺寸，但内部按网格规格计算，可能出现 `size_adjusted=true`
- 仅用 `gsettings` 改 `desktop-use-auto-origanization` **不会**完整驱动整理 widget；完整开关用 `organization.enable/disable`
- 后台启停桌面用 `nohup`；日志默认 `/tmp/peony.log`
- 桌面小插件与分区共用同一 DBus 服务 `org.ukui.peony.desktop`，Tool 前缀 `desktop.widget.*` 与 `desktop.partition.*` 并存
- `desktop.widget.add` 与 UI 插件管理器相同，会自动避让重叠；勿与命令行调试选项 `-a`（裸 `addWidget`）混为一谈
- 修改本 Skill 时，Tool 名以代码 `PartitionToolWrapper::supportedTools()` 为准（`peony-qt-desktop/ai-tools/`），小插件业务封装见 `widget-service.*`

---

## 十、与代码模块对应（维护者）

| Skill 概念 | 代码位置 |
|------------|----------|
| 分区管理器 | `DesktopOrganizationManager`（`desktop-window-manager.h`） |
| AI Tool 封装（分区） | `peony-qt-desktop/ai-tools/partition-service.*` |
| AI Tool 封装（小插件） | `peony-qt-desktop/ai-tools/widget-service.*` |
| Tool 路由 | `partition-tool-wrapper.*`（含 `desktop.widget.*`） |
| DBus 入口 | `desktop-partition-dbus-service.*` |
| 注册时机 | `DesktopWindowManager::initPeonyDbusService()` |
| 底层添加/删除 | `PlatformWindow::addWidgetFromVariant`、`DesktopWidgetsManager::removeWidget` |
