# openKylin 源码包同步上游

帮助 openKylin 开发者同步上游开源项目源码的技能。

## 适用场景

- openKylin 使用的开源软件包需要升级到新版本
- 需要将 openKylin 的修改同步回上游社区
- 遵循 Debian/Ubuntu 打包规范管理源码包

## Git 分支结构

openKylin 采用多分支管理源码包，每个包可能包含以下分支：

| 分支类型 | 说明 | 示例 |
|---------|------|------|
| `upstream` | 上游源码分支（不含 debian 目录） | 保存上游原始代码 |
| `native` | 开发分支（含 debian 目录） | `openkylin/yangtze` |
| `quilt` | 打包分支（patch 形式保存修改） | `packaging/openkylin/yangtze` |
| `patch-queue` | 临时分支（CI 构建使用） | `patch-queue/packaging/...` |

## 分支命名规范

| 发行版 | 开发分支命名 |
|-------|------------|
| 银河麒麟 V10 SP1 | `yhkylin/v101` |
| openKylin 长江版本 | `openkylin/yangtze` |

对应的 quilt 打包分支：`packaging/yhkylin/v101`

## 更新上游版本流程

### 步骤 1：准备工作

```bash
# 克隆源码仓库
git clone git@gitee.com:openkylin/<包名>.git
cd <包名>

# 查看当前分支状态
git branch -a
```

### 步骤 2：获取上游新版本

#### 方式 A：从上游发布页下载

```bash
# 从上游社区（如 openEuler、Debian、Ubuntu）下载新版本源码
# 文件命名需符合格式：<package-name>_<version>.orig.tar.xz

# 如下载 requests-2.27.1.tar.gz
tar -xaf requests-2.27.1.tar.gz
mv requests requests-2.27.1
tar -czf requests-2.27.1.orig.tar.gz requests-2.27.1
```

#### 方式 B：从 git 仓库获取

```bash
# 克隆上游仓库
git clone <上游仓库地址>
cd <仓库目录>

# 切换到对应 tag 或分支
git checkout <version-tag>
```

### 步骤 3：导入新版本

使用 `gbp`（git-buildpackage）工具导入上游源码：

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

### 步骤 4：筛选旧版本 Patch

```bash
# 查看现有 patches
quilt series

# 检查每个 patch 是否仍适用于新版本
# 研发的 patch：需与相关研发确认是否仍需要
# 其他 OS 的 patch：需结合新版源码确认
```

### 步骤 5：合并 Patch

#### 应用其他 OS 发行版的 patch

```bash
# 使用 git am 应用 patch（保留提交信息）
git am <patch文件>

# 或使用 git apply（不保留提交信息）
git apply <patch文件>
git add .
git commit -m "Apply patch description"
```

#### 使用 quilt 管理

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

### 步骤 6：修改 debian 目录

根据新版本源码更新构建文件：

```bash
# 更新 debian/control
# 更新 debian/rules
# 更新 debian/changelog（保留原有 changelog 信息）
# 其他必要文件
```

### 步骤 7：编译验证

```bash
# 切换到开发分支
git checkout openkylin/yangtze

# 在源码目录执行编译测试
# 验证编译通过后再推送
```

## 同步修改回上游

openKylin 的某些通用修改可以贡献回上游社区：

### 工作流程

```
1. 在 openKylin 分支开发并测试
2. 生成 patch 文件
3. 提交到 openKylin 外网仓库的 upstream 分支
4. 上游 maintainer 合并 patch，发布新版本
5. openKylin 导入新版本
```

### 生成 Patch

```bash
# 在 native 开发分支上
git format-patch -1 HEAD

# 生成多个 patch
git format-patch -n HEAD~3..HEAD
```

### 提交到上游

根据上游社区的贡献流程提交 patch：
- Linux 内核：通过邮件发送 `git send-email`
- openEuler：通过 Gitee PR
- Debian：通过邮件或 FTP 管理员

## CI 流程

```
开发者提交 → PR 创建 → CI 编译（OKBS平台）→ maintainer 审查 → 合并
```

CI 平台自动完成 native 分支到 quilt 分支的同步。

## 常用命令速查

| 操作 | 命令 |
|-----|------|
| 克隆仓库 | `git clone git@gitee.com/openkylin/<包名>.git` |
| 导入上游版本 | `gbp import-orig <压缩包> --upstream-branch=upstream` |
| 查看补丁列表 | `quilt series` |
| 添加新补丁 | `quilt new <序号>-<描述>.patch` |
| 刷新补丁 | `quilt refresh` |
| 生成 patch | `git format-patch -1 HEAD` |
| 应用 patch | `git am <patch文件>` |

## 参考资料

- [openKylin 源码包 git 工作流](https://gitee.com/openkylin/docs/blob/master/04_%E7%A4%BE%E5%8C%BA%E8%B4%A1%E7%8C%AE/%E5%BC%80%E5%8F%91%E6%8C%87%E5%8D%97/openKylin%E6%BA%90%E7%A0%81%E5%8C%85git%E5%B7%A5%E4%BD%9C%E6%B5%81.md)
- [openKylin 源码自主选型构建流程](https://docs.openkylin.top/zh/04_%E7%A4%BE%E5%8C%BA%E8%B4%A1%E7%8C%AE/%E5%BC%80%E5%8F%91%E6%8C%87%E5%8D%97/openKylin%E6%BA%90%E7%A0%81%E8%87%AA%E4%B8%BB%E9%80%89%E5%9E%8B%E6%9E%84%E5%BB%BA%E6%B5%81%E7%A8%8B)
