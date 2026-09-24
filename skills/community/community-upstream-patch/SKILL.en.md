# openKylin Source Package Upstream Sync

A skill that helps openKylin developers synchronize source code from upstream open source projects.

## Applicable Scenarios

- An open source software package used by openKylin needs to be upgraded to a new version
- openKylin changes need to be synced back to the upstream community
- Source packages are managed following Debian/Ubuntu packaging conventions

## Git Branch Structure

openKylin manages source packages with multiple branches. Each package may contain the following branches:

| Branch type | Description | Example |
|---------|------|------|
| `upstream` | Upstream source branch (without the debian directory) | Stores the original upstream code |
| `native` | Development branch (with the debian directory) | `openkylin/yangtze` |
| `quilt` | Packaging branch (changes stored as patches) | `packaging/openkylin/yangtze` |
| `patch-queue` | Temporary branch (used by CI builds) | `patch-queue/packaging/...` |

## Branch Naming Conventions

| Distribution | Development branch naming |
|-------|------------|
| Galaxy Kylin V10 SP1 | `yhkylin/v101` |
| openKylin Yangtze release | `openkylin/yangtze` |

The corresponding quilt packaging branch: `packaging/yhkylin/v101`

## Upstream Version Update Workflow

### Step 1: Preparation

```bash
# 克隆源码仓库
git clone git@gitee.com:openkylin/<包名>.git
cd <包名>

# 查看当前分支状态
git branch -a
```

### Step 2: Obtain the New Upstream Version

#### Option A: Download from the Upstream Release Page

```bash
# 从上游社区（如 openEuler、Debian、Ubuntu）下载新版本源码
# 文件命名需符合格式：<package-name>_<version>.orig.tar.xz

# 如下载 requests-2.27.1.tar.gz
tar -xaf requests-2.27.1.tar.gz
mv requests requests-2.27.1
tar -czf requests-2.27.1.orig.tar.gz requests-2.27.1
```

#### Option B: Fetch from a Git Repository

```bash
# 克隆上游仓库
git clone <上游仓库地址>
cd <仓库目录>

# 切换到对应 tag 或分支
git checkout <version-tag>
```

### Step 3: Import the New Version

Use the `gbp` (git-buildpackage) tool to import the upstream source:

```bash
# 导入上游版本到 upstream 分支
gbp import-orig <新版本压缩包> \
  --no-merge \
  --pristine-tar \
  --upstream-branch=upstream

# 推送 upstream 分支和标签
git checkout upstream
git push
git push --tags
```

### Step 4: Review Existing Patches

```bash
# 查看现有 patches
quilt series

# 检查每个 patch 是否仍适用于新版本
# 研发的 patch：需与相关研发确认是否仍需要
# 其他 OS 的 patch：需结合新版源码确认
```

### Step 5: Apply Patches

#### Apply patches from other OS distributions

```bash
# 使用 git am 应用 patch（保留提交信息）
git am <patch文件>

# 或使用 git apply（不保留提交信息）
git apply <patch文件>
git add .
git commit -m "Apply patch description"
```

#### Manage with quilt

```bash
# 查看所有补丁
quilt series

# 添加新补丁
quilt new 001-fix-xxx.patch
quilt add <修改的文件>
# ... 编辑文件 ...
quilt refresh

# 推送补丁到当前分支
quilt push -a
```

### Step 6: Update the debian Directory

Update the build files according to the new version source:

```bash
# 更新 debian/control
# 更新 debian/rules
# 更新 debian/changelog（保留原有 changelog 信息）
# 其他必要文件
```

### Step 7: Build Verification

```bash
# 切换到开发分支
git checkout openkylin/yangtze

# 在源码目录执行编译测试
# 验证编译通过后再推送
```

## Syncing Changes Back Upstream

Some generic openKylin changes can be contributed back to the upstream community:

### Workflow

```
1. 在 openKylin 分支开发并测试
2. 生成 patch 文件
3. 提交到 openKylin 外网仓库的 upstream 分支
4. 上游 maintainer 合并 patch，发布新版本
5. openKylin 导入新版本
```

### Generating Patches

```bash
# 在 native 开发分支上
git format-patch -1 HEAD

# 生成多个 patch
git format-patch -n HEAD~3..HEAD
```

### Submitting Upstream

Submit patches following the upstream community's contribution process:
- Linux kernel: via email with `git send-email`
- openEuler: via Gitee PR
- Debian: via email or the FTP master

## CI Workflow

```
开发者提交 → PR 创建 → CI 编译（OKBS平台）→ maintainer 审查 → 合并
```

The CI platform automatically completes the sync from the native branch to the quilt branch.

## Command Cheat Sheet

| Operation | Command |
|-----|------|
| Clone a repository | `git clone git@gitee.com/openkylin/<包名>.git` |
| Import an upstream version | `gbp import-orig <压缩包> --upstream-branch=upstream` |
| List patches | `quilt series` |
| Add a new patch | `quilt new <序号>-<描述>.patch` |
| Refresh patches | `quilt refresh` |
| Generate a patch | `git format-patch -1 HEAD` |
| Apply a patch | `git am <patch文件>` |

## References

- [openKylin source package git workflow](https://gitee.com/openkylin/docs/blob/master/04_%E7%A4%BE%E5%8C%BA%E8%B4%A1%E7%8C%AE/%E5%BC%80%E5%8F%91%E6%8C%87%E5%8D%97/openKylin%E6%BA%90%E7%A0%81%E5%8C%85git%E5%B7%A5%E4%BD%9C%E6%B5%81.md)
- [openKylin source self-selection build workflow](https://docs.openkylin.top/zh/04_%E7%A4%BE%E5%8C%BA%E8%B4%A1%E7%8C%AE/%E5%BC%80%E5%8F%91%E6%8C%87%E5%8D%97/openKylin%E6%BA%90%E7%A0%81%E8%87%AA%E4%B8%BB%E9%80%89%E5%9E%8B%E6%9E%84%E5%BB%BA%E6%B5%81%E7%A8%8B)
