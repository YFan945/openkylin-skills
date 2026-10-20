---
name: ukui-ufile-mcp
description: 通过 MCP 使用 UKUI File Framework（本地文件复制/移动/回收站/搜索等）；须先启动 ukui-file-framework-dbus 并在 OpenClaw 中注册该 MCP 服务。
metadata:
  openclaw:
    os:
      - linux
    requires:
      bins:
        - ukui-file-framework-dbus
---

# UKUI UFile MCP（OpenClaw 技能）

本技能说明如何让 OpenClaw 代理**通过 MCP** 调用 **UKUI File Framework** 暴露的工具。工具由 `ufile-mcp-server`（随 `ukui-file-framework-dbus` 进程启动）提供，与仓库内 `dbus/mcp_tools_query.cpp`、`dbus/mcp_tools_operation.cpp` 中的注册一致。

## 1. 前置条件

1. **会话中已运行 D-Bus 服务**（会内嵌启动 MCP 服务端）：
   - 可执行文件一般为 `ukui-file-framework-dbus`（包 `ukui-file-framework-dbus`）。
2. **默认传输**：SSE，环境变量（可选）：
   - `UFILE_MCP_TRANSPORT`：`sse`（默认）、`ipc`、`auto`
   - `UFILE_MCP_HOST`：默认 `127.0.0.1`
   - `UFILE_MCP_PORT`：默认 `8805`
   - `UFILE_MCP_ENDPOINT`：默认 `/mcp/ufile`
3. 代理须能访问上述地址（本机或端口转发）。

## 2. 在 OpenClaw 中注册 MCP 服务

使用 OpenClaw 的 MCP 客户端注册表（`openclaw mcp set`），将 UFile 作为远端 SSE 服务接入，例如：

```bash
openclaw mcp set ukui-ufile '{
  "url": "http://127.0.0.1:8805/mcp/ufile",
  "headers": {}
}'
```

若你的 OpenClaw 版本要求显式声明传输，可改为文档中的 `transport` 字段形式（与 `openclaw doctor` 修复后的配置一致）。注册后执行 `openclaw mcp list` / 重启 gateway，确保运行时加载该 server。

## 3. URI 规则（必须遵守）

- 所有路径参数须为 **`file://` + 绝对路径** 的 URI，或回收站项使用 **`trash://`**。
- **拒绝相对路径**与 **`~` 简写**；应展开为真实绝对路径（如 `$HOME/文档/...`）。
- 用户说「桌面 / 下载 / 文档」时，先解析为 XDG 目录的绝对路径再拼 `file://`。
- 需要可传输形式时优先使用 **percent-encoded** 的 URI（服务端会规范化）。

## 4. 工具清单（MCP 工具名 → 用途）

下列名称与代码中 `registerTool` 的第一个参数**完全一致**，便于在 OpenClaw / MCP 客户端中自动发现。

### 4.1 只读 / 查询（同步）

| 工具名 | 说明 |
|--------|------|
| `resolve_path` | 参数 `path`：绝对路径或 URI → 规范化 URI，并返回 `exists`。 |
| `list_directory` | 参数 `uri`：列出目录项。 |
| `get_file_info` | 参数 `uri`：mime、mode、owner、符号链接、回收站原路径等。 |
| `get_file_info_batch` | 参数 `uris`：字符串数组，批量元数据。 |
| `exists` | 参数 `uri`：是否存在。 |
| `read_file` | 参数 `uri`；可选 `offset`、`maxBytes`（默认 4096）。文本直接返回；二进制以 base64 resource 返回。 |
| `list_trash` | 无参数；详细列表（含 `origPath`、`deletionDate` 等）。 |
| `get_real_path` | 参数 `uri`：解析符号链接后的规范路径。 |
| `search` | 参数 `rootUri`、`pattern`；可选 `recursive`（默认 true）、`maxResults`（默认 1000）。递归按名称/Glob 搜索。 |

### 4.2 写操作（多为异步）

| 工具名 | 说明 |
|--------|------|
| `copy_files` | `srcUris` + `destUri`（目标目录或约定路径）。 |
| `move_files` | 同上。 |
| `delete_files` | `srcUris`：**永久删除**，不可撤销。 |
| `trash_files` | `srcUris`：移入回收站。 |
| `empty_trash` | 无参数：清空回收站（不可撤销）。 |
| `rename_file` | `srcUri` + `newName`（仅文件名，非完整路径）。 |
| `rename_batch` | `srcUris` + `newNames`（一一对应）。 |
| `rename_batch_with_template` | `srcUris` + `template`（自动编号模板）。 |
| `create_directory` | `uri`：创建目录。 |
| `create_file` | `uri`：创建空文件。 |
| `create_link` | `linkUri`、`targetUri`；可选 `symbolic`（默认 true）。 |
| `untrash` | `trashUris`；可选 `destUri`（**空字符串表示恢复到原路径**）。 |
| `set_attributes` | `uri`；可选 `mode`（八进制整数）、`owner`/`group` 或 `uid`/`gid`。 |

### 4.3 异步任务控制与可观测

| 工具名 | 说明 |
|--------|------|
| `list_operations` | 可选 `includeFinished`：列出跟踪中的操作及状态。 |
| `get_operation_status` | `operationId`：单条状态。 |
| `pause_operation` / `resume_operation` | `operationId`。 |
| `undo_last_operation` | 无参数：撤销上一笔**可撤销**操作（见服务端策略）。 |
| `get_metrics` | 无参数：聚合指标（启动/成功/失败/错误/字节等）。 |

## 5. 推荐工作流（给模型）

1. **先读后写**：未知路径时用 `resolve_path` 或 `get_real_path`，再用 `get_file_info` / `exists`。
2. **批量元数据**：优先 `get_file_info_batch`，减少往返。
3. **删除**：默认优先 `trash_files`；仅当用户明确要求永久删除时使用 `delete_files`。
4. **发起 `copy_files` / `move_files` 等异步工具后**：用返回的 `operationId` 调用 `get_operation_status` 或 `list_operations` 确认完成；长时间任务可用 `pause_operation` / `resume_operation`。
5. **撤销**：在允许的场景下使用 `undo_last_operation`（与 `OperationHistory` 一致；永久删除、清空回收站等通常不可撤销）。
6. **搜索**：大目录设置合理 `maxResults`，避免一次性结果过大。

## 6. 安全与策略

- 服务端可能通过 **Policy / Authorization** 拒绝敏感系统路径或危险操作；错误码多为 **GIO 风格**（如权限拒绝）。
- 不要将用户提供的字符串直接当作 shell 路径拼接；始终走 MCP 工具与绝对 `file://` URI。

## 7. 与仓库的对应关系

- MCP 工具实现：`dbus/mcp_tools_query.cpp`、`dbus/mcp_tools_operation.cpp`
- 传输与能力声明：`dbus/mcp_integration.cpp`
- 接口说明：`docs/03-接口规范.md`

将本目录复制或链接到 OpenClaw 技能搜索路径（如 `~/.openclaw/skills/` 或工作区 `/.agents/skills/`）后，执行 `openclaw skills list` 验证加载。
