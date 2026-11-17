---
name: okbs-build-checker
description: Query the build status of any component on the openKylin Build Service (OKBS), with filtering by project/series and comparison against historical records to generate change reports. Use when the user mentions checking build status, OKBS, build progress, UKUI builds, package build status, upload progress, build status, the build status of a given component, and so on.
---

# OKBS Build Status Query

## Overview
This skill queries the build status of any component on the openKylin Build Service (OKBS), automatically compares against historical records, and generates detailed reports covering new uploads, status changes, and architecture coverage. It is not limited to specific components or versions and supports any package name list specified by the user.

## Trigger Scenarios
Use when the user mentions any of the following intents:
- Check build status, OKBS status, build progress
- Compiling XX, uploading XX, building XX (XX is any component name)
- Package build status, build checks, compile checks
- build status, OKBS check
- Summarize the latest package uploads and build progress
- View the build status of package XX

## Prerequisites
The `agent-browser` skill must be loaded first. Load it via `skill_load agent-browser` before performing browser operations.

## Determine the Query Scope
Clarify the following parameters before executing (ask proactively if the user has not specified them):

1. **Component/package list**: which packages does the user want to check? It can be:
   - A specific list of package names (e.g. ukui-menu, peony, kylin-search)
   - A component series (e.g. "all packages of UKUI 4.24")
   - All uploaded packages of a project
   - If the user has not specified, get recently uploaded packages from the OKBS Latest uploads page
2. **Project series**: defaults to `huanghe` (the Huanghe series); if the user specifies another series, use the user's choice
3. **OKBS address**: https://build.openkylin.top/openkylin/{series}

## Workflow

### 1. Confirm Query Parameters
- Confirm the component package list
- Confirm the project series (default huanghe)
- Confirm whether to compare against history (default: compare with the most recent historical report)

### 2. Browser Automation
Use the agent-browser skill to access OKBS and perform the following operations:

1. Open the build page `https://build.openkylin.top/openkylin/{series}`
2. Wait for the page to finish loading, then save a screenshot as `latest_uploads.png`
3. For each component package:
   - Enter the package name in the search box
   - Click search
   - View the build list and save a screenshot as `{包名}_builds.png`
   - Record the following information:
     * Version number
     * Upload time
     * Uploader
     * Build status per architecture (amd64, arm64, loong64, riscv64, rv64g and all other architectures shown on the page)

### 3. Data Organization and Comparison
- Look up historical reports (path format `recent_memory/project/{组件标识}_build_status_YYYYMMDD.md`)
- Compare status changes for each package:
  * Newly uploaded packages
  * Version updates
  * Build status changes (success→failure, failure→success, missing dependency→success, etc.)
- Compute architecture success rates

### 4. Generate the Report
Generate a Markdown report containing:

```markdown
# {组件标识} 编译状态报告

**检查日期**: YYYY-MM-DD
**检查来源**: https://build.openkylin.top/openkylin/{series}

---

## 一、总表：包编译状态

| 包名 | 版本 | 上传时间 | 上传者 | amd64 | arm64 | loong64 | riscv64 | rv64g | 备注 |
|------|------|----------|--------|-------|-------|---------|---------|-------|------|
| ... | ... | ... | ... | ✅ | ✅ | ⚠️ | ✅ | ⏳ | - |

**状态图例**:
- ✅ 成功 (FULLYBUILT)
- ❌ 失败 (FAILEDTOBUILD)
- ⚠️ 缺依赖 (MANUALDEPWAIT)
- ⏳ 待构建 (NEEDSBUILD)
- N/A 不适用

---

## 二、与YYYY-MM-DD对比的变化点

### 2.1 新上传的包

### 2.2 构建状态改善

### 2.3 新增阻塞项

---

## 三、当前关键阻塞项

---

## 四、架构覆盖率分析

| 架构 | 已成功 | 失败 | 缺依赖 | 待构建 | 总计 | 成功率 |
|------|--------|------|--------|--------|------|--------|

---

## 五、建议处理顺序

---

## 六、截图存档

截图已保存至: `browser/screenshots/{组件标识}/`

---

**报告生成时间**: YYYY-MM-DD
**数据来源**: https://build.openkylin.top/openkylin/{series}
```

### 5. Save the Report
- Report save path: `recent_memory/project/{组件标识}_build_status_YYYYMMDD.md`
  - The component identifier is derived from the package name prefix or a user-specified name (e.g. ukui_424, kylin_search)
- Screenshot save path: `browser/screenshots/{组件标识}/`

## Input Parameters
- **Package list**: required, the package name list specified by the user; if the user has not specified one, get recent uploads from Latest uploads
- **Project series**: optional, default `huanghe`
- **Comparison baseline date**: optional, default is the most recent historical report
- **Component identifier**: optional, used for report naming and archiving, default is the common prefix of the package names

## Output Format
- Build status report in Markdown format
- Includes comparison changes, architecture success rates, and key blockers
- Send the report file path via the `computer://` protocol
- Provide a summary of key changes in the reply (new uploads, improvements, blockers)

## Edge Case Handling

### OKBS Page Unreachable
- Check the network connection and verify the URL is correct
- If unreachable, inform the user and suggest retrying later

### No Historical Records to Compare
- On the first query, generate only a current status report
- Note in the report: "first query, no historical comparison"

### Package Not Found on OKBS
- Note in the report that "the package was not found"
- It may be a new package or a renamed package; ask the user to confirm the package name

### Browser Timeout
- Slow OKBS page loading causes timeouts
- Query in batches of 5-10 packages
- Or wait for the user to specify the priority packages to query

### Large Number of Packages
- When the user asks about an entire series or a large number of packages, get an overview from the Latest uploads page first
- If per-package detailed status is needed, execute in batches to avoid timeouts

## Examples

**Example 1**: query a specific component
- User input: "Check the latest UKUI 4.24 package uploads and build progress"
- Execution: confirm the package list → access OKBS → check one by one → compare with history → generate the report
- Output path: `recent_memory/project/ukui_424_build_status_20260615.md`

**Example 2**: query specified packages
- User input: "Check the build status of peony and kylin-search"
- Execution: package list=[peony, kylin-search] → access OKBS → check the 2 packages → generate the report
- Output path: `recent_memory/project/peony_kylin-search_build_status_20260615.md`

**Example 3**: query a recent uploads overview
- User input: "What new packages have been uploaded to OKBS recently"
- Execution: access Latest uploads → extract the recent upload list → generate the overview
- Output: reply directly with the overview; no need to check detailed status per package
