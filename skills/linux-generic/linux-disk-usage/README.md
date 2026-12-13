# Linux 磁盘使用分析

中文 | [English](README.en.md)

面向 openKylin/Linux 的文件系统容量与目录占用诊断。脚本使用 Python 3.8 及以上版本的标准库和 Linux 的 `/proc/self`，以当前账号执行，向标准输出返回 JSON。

## 调用接口

从本技能目录运行。

```bash
python3 scripts/disk_usage.py usage
python3 scripts/disk_usage.py usage --path /var/log
python3 scripts/disk_usage.py scan --path /var/log --top 10
python3 scripts/disk_usage.py scan --path '/data/项目 文件' --max-entries 100000 --timeout 60
```

| 命令和参数 | 含义 |
| --- | --- |
| `usage` | 列出当前挂载命名空间内可见的挂载点。总览过滤常见网络文件系统和内核伪文件系统，保留本地文件系统、overlay 和 tmpfs 等。 |
| `usage --path PATH` | 查询该路径实际所在的挂载点，可显式查询网络文件系统和被总览过滤的类型。 |
| `scan --path PATH` | 扫描起始目录，统计直属子目录和所有层级的普通文件。 |
| `scan --top N` | 两个榜单各返回至多 N 项，取值 1–100，默认 10。 |
| `scan --max-entries N` | 最多检查 N 个目录条目，取值 1–1000000，默认 200000。 |
| `--timeout SECONDS` | 两个命令各自的采集超时，取值 1–300 秒，默认 30。超时返回错误。 |

`PATH` 必须是 Linux 绝对路径，支持空格和非 ASCII 文件名。显式传入的起始路径按系统规则解析符号链接。扫描结果中的 `path` 为实际打开的目录路径。

## JSON 与退出码

| 字段 | 含义 |
| --- | --- |
| `status` | `ok` 完成，`empty` 总览无匹配挂载点，`partial` 返回可用部分及限制，`error` 失败。 |
| `mode`、`path` | 成功或部分成功时，返回命令和目标路径。无路径的总览中 `path` 为 `null`。 |
| `volumes` | `usage` 的挂载点行。每行给出 `mount`、`filesystem`、`total_bytes`、`used_bytes`、`available_bytes`、`used_percent`、`inodes_total`、`inodes_used`、`inodes_available`、`inodes_used_percent`。 |
| `issues` | `usage` 的挂载点查询问题。每项包含 `mount` 和 `error`。 |
| `top_directories`、`top_files` | `scan` 的排行。每项包含 `path` 和 `allocated_bytes`，按分配字节降序，同值按路径降序。 |
| `allocated_bytes` | `scan` 在当前范围内统计到的分配空间，包含起始目录自身。 |
| `top`、`max_entries`、`entries_scanned`、`entry_limit_reached` | `scan` 的排行上限、扫描预算、实际检查条目数和是否因预算跳过剩余条目。 |
| `skipped_mounts`、`skipped_symlinks`、`skipped_hardlinks`、`walk_errors` | 跳过的子挂载、符号链接和重复硬链接数量，以及按错误码统计的扫描问题。 |
| `error` | `error` 状态下的稳定错误码。 |

退出码 0 对应 `ok`、`empty`、`partial`，2 对应 `invalid_arguments`，1 对应采集失败。采集错误包括 `unsupported_platform`、`mount_table_unavailable`、`invalid_mount_table`、`mount_id_unavailable`、`mount_table_changed`、`path_missing`、`not_directory`、`permission_denied`、`symlink_loop`、`entry_changed`、`io_error`、`timeout`。使用 `--help` 查看纯文本帮助。

### 统计口径

- 容量来自 Linux 文件系统统计。已用量为总量减空闲量，可用量采用普通用户可用的计数。使用率为已用量除以已用量加可用量，向上取整。文件系统无 inode 统计或分母无效时，对应字段为 `null`。同一个文件系统可能出现在多个挂载点，按挂载点展示这些行。
- 排行按 `st_blocks × 512` 记录分配空间，包含目录自身占用。稀疏文件的分配空间可能小于逻辑长度。硬链接按设备和 inode 去重，计入首次遇到的路径。写时复制或共享数据块会影响空间归因。
- 扫描依据启动时读取的挂载表跳过子挂载点，包括同一设备上的 bind mount，并以设备号检测跨文件系统条目。仅统计可读取的目录和普通文件，跳过符号链接及特殊文件。扫描期间的文件和挂载变化会影响结果。
- 目录结果受权限和预算影响，部分结果只代表已检查的范围。文件排行与目录排行互相重叠。文件系统容量还可能受到保留空间、元数据、快照和已删除但仍被进程打开的文件影响。指定路径仅用于找到所属的挂载点，容量统计覆盖该挂载点所在的文件系统。

## Agent 调用示例

用户问“`/var/log` 写入时报磁盘满，哪里占了空间？”。Agent 先调用 `usage --path /var/log`，从 `volumes[0]` 报告所属挂载点、可用字节和 inode。随后运行 `scan --path /var/log --top 5`，按 `allocated_bytes` 列出占用最高的条目。若返回 `partial`，根据 `walk_errors` 和 `entry_limit_reached` 明示覆盖范围。只有明确的使用率或 inode 数据支持时，才将相应资源耗尽作为诊断结论。

## 权限和数据范围

脚本通过本机内核接口读取挂载信息和文件元数据，以调用账号的权限运行。分析过程无自动提权、文件内容读取、上传或清理操作。结果中的路径可能含个人信息，Agent 按当前请求的授权范围扫描和展示。调用脚本时将路径作为独立参数传递。

## 测试

```bash
python3 -m unittest discover -s tests -v
```

测试覆盖参数检查、统计口径、挂载表转义、扫描限制、跨挂载跳过和 CLI。Linux 集成测试调用无参 `usage` 并与 `statvfs` 核对，通过真实的 `SIGALRM` 中断子进程中的阻塞操作。复跑安装后验收与核对 Agent 工具调用见 [测试与验收](references/testing.md)。
