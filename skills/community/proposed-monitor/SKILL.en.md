# openKylin PROPOSED Branch Monitoring Skill

## Skill Description
Monitors newly uploaded packages on the openKylin PROPOSED branch and their per-architecture build status, automatically identifies new packages, computes build success rates, flags failing packages that need attention, and generates a summary report to notify the user.

## Use Cases
- Periodically check version updates on the PROPOSED branch
- Track per-architecture build status and discover build failures that need handling
- Track release management progress to support release decisions

## Monitoring Page
```
https://build.openkylin.top/+kylin/series_diff?distro=openkylin&series=huanghe&pocket1=RELEASE&pocket2=PROPOSED
```

## Execution Flow

### 1. Open the Monitoring Page
Use the `agent-browser` skill to open the page above and retrieve detailed information for all packages.

### 2. Scrape Package Information
For each package, extract the following fields:
- Package name
- RELEASE version
- PROPOSED version
- Upload time (parsed from the PROPOSED version timestamp)
- Build issues column (shows architectures with problems and their status)

### 3. Filter by Year
**Keep only packages whose PROPOSED version timestamp starts with the target year (e.g. `2026-`)**

### 4. Read History Records
Read the record file and compare to find newly added packages.

### 5. Collect Build Status
For each package, check the build status of the 6 architectures:
- **amd64**
- **arm64**
- **i386**
- **loong64**
- **riscv64**
- **rv64g**

### 6. Build Status Determination Rules (Key!)

| Status | Condition |
|------|----------|
| ✅ Success | The architecture does **not** appear in the "build issues" column |
| ⚙️ In progress | The architecture shows the orange in-progress icon `@@/processing` |
| ❌ Failed | The architecture shows the red failure icon `@@/no` |

**Core principle**: an architecture not shown in the build issues column = that architecture built successfully

### 7. Generate the Summary Report

#### Report Template

```markdown
## 📋 openKylin PROPOSED 分支汇总报告（检查日期）

### 📊 总体统计
| 指标 | 数值 |
|------|------|
| 目标年份总包数 | **N** 个 |
| 本次新增包 | **N** 个 |
| 架构成功数 | N |
| 架构失败数 | N |
| 架构处理中 | N |

### 📦 本次新增包（如有）
| 包名 | 版本 | 上传时间 |
|------|------|----------|

### 🏗️ 各架构编译状态
| 架构 | 成功 ✅ | 失败 ❌ | 处理中 ⚙️ |
|------|--------|--------|----------|
| amd64 | N | N | N |
| arm64 | N | N | N |
| i386 | N | N | N |
| loong64 | N | N | N |
| riscv64 | N | N | N |
| rv64g | N | N | N |

### ⚠️ 需重点关注的包
**全架构失败**：
- 包名 - 失败架构列表

**失败率较高的架构**：
- 架构名 - 失败N个包

### 📅 近期上传情况
| 日期 | 上传包数 |
|------|----------|
```

### 8. Update the Record File
Append or update the latest data in the record file.

## Configuration Parameters

| Parameter | Default | Description |
|------|--------|------|
| Monitoring year | 2026 | Only count packages uploaded in that year |
| Series | huanghe | openKylin release series |
| Monitored architectures | amd64, arm64, i386, loong64, riscv64, rv64g | List of architectures to check |

See [config.json](config.json) for detailed configuration

## Dependent Skills
- `agent-browser`: browser automation, to open the monitoring page and scrape data

## Outputs
1. **Summary report**: the briefing sent to the user
2. **Record file**: complete history records (Markdown format)

## Notes
1. Only count packages whose PROPOSED version timestamp starts with the target year
2. Check the build status of all 6 architectures for every package
3. Follow the "not shown means success" principle when determining build status
4. The record file is used for historical comparison to find newly added packages
5. Packages failing on all architectures must be specially flagged and handled with priority
6. **riscv64 and rv64g are two different architectures and must be counted separately**

## Scheduled Execution Tips
You can create a scheduled task via Calendar to run it daily or weekly:
- summary: "Check PROPOSED branch build status"
- description: reference the execution flow of this skill
- time_range: ±30 minutes (not a time-sensitive task)
