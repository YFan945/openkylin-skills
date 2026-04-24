# openKylin 向上游提交 Patch

帮助开发者将 openKylin 社区的修改提交到上游项目（如 openEuler、Linux 内核）的技能。

## 功能概述

- 自动识别本地修改的分支和文件
- 生成符合规范的 patch 文件
- 指导向对应的上游仓库提交 PR/MR
- 支持 openEuler 内核、GNULibc 等上游项目

## 适用场景

- 修复了 openKylin 特定问题后，希望同步到上游
- 需要向 Linux 内核或上游社区贡献代码
- 需要遵循 openEuler/openKylin 打包规范向上游提交

## openKylin Git 分支结构

```
┌─────────────────────────────────────────────────────┐
│ upstream（上游，只读）                                │
│   └── 同步自 openEuler 等上游仓库                   │
├─────────────────────────────────────────────────────┤
│ native（native开发分支）                             │
│   └── openKylin 自主开发的部分                      │
├─────────────────────────────────────────────────────┤
│ quilt（quilt打包分支）                               │
│   └── debian/patches/ 存放增量补丁                  │
├─────────────────────────────────────────────────────┤
│ patch-queue（patch-queue分支）                      │
│   └── 由 quilt 管理，用于生成 quilt 分支的 patches │
└─────────────────────────────────────────────────────┘
```

### 分支命名规范

| 分支类型 | 命名格式 | 示例 |
|---------|---------|------|
| 上游同步分支 | `openkylin/<发行版代号>` | `openkylin/yangtze`（Yangtze 杨子江） |
| native 开发分支 | `native/<功能名>` | `native/ukui-integration` |
| quilt 打包分支 | `quilt/<包名>` | `quilt/krb5` |

## 向上游提交 Patch 流程

### 步骤 1：确认上游仓库

根据修改内容确定对应的上游仓库：

| 修改类型 | 上游仓库 |
|---------|---------|
| 内核相关 | `https://gitee.com/openeuler/kernel` |
| 基础库 | `https://gitee.com/openeuler/<包名>` |
| 桌面环境 | `https://gitee.com/openkylin/<包名>` 或对应上游 |
| 系统工具 | `https://gitee.com/openeuler/<包名>` |

### 步骤 2：准备 Patch

#### 方式 A：使用 quilt 管理补丁（推荐用于打包分支）

```bash
# 在 quilt 分支上工作
git checkout quilt/<包名>

# 编辑源码后生成新补丁
quilt new <序号>-<描述>.patch
quilt add <修改的文件>
# ... 进行代码修改 ...
quilt refresh

# 查看所有补丁
quilt series

# 生成最终 patch 文件
git format-patch -o /tmp/patches debian/upstream
```

#### 方式 B：直接使用 git 生成 patch

```bash
# 在工作分支上
git checkout -b my-fix
# ... 进行代码修改 ...
git add <修改的文件>
git commit -m "描述: 修复了 XXX 问题"

# 生成单个 patch
git format-patch -1 HEAD

# 生成多个 patch
git format-patch -n HEAD~3..HEAD
```

### 步骤 3：检查 Patch 格式

```bash
# 查看生成的 patch 文件
ls /tmp/patches/*.patch

# 检查 patch 内容
cat /tmp/patches/0001-xxx.patch
```

### 步骤 4：提交到上游

#### 方式 A：通过 Gitee PR（推荐）

```bash
# fork 上游仓库到自己的账号
# 添加 fork 仓库为 remote
git remote add myfork https://gitee.com/<用户名>/<仓库名>

# 推送分支到 fork 仓库
git push myfork my-fix

# 在 Gitee 网页上创建 PR 到上游仓库
```

#### 方式 B：通过邮件发送 patch（Linux 内核风格）

```bash
# 配置邮件
git config sendemail.to <上游邮件列表>
git config sendemail.smtpserver <SMTP服务器>

# 发送 patch
git send-email --to=<邮件列表> /tmp/patches/*.patch
```

### 步骤 5：跟踪状态

- Gitee PR：等待 maintainer 审查，注意回复评论
- 邮件列表：等待 maintainer 回复，可能需要多次修订

## CI 流程说明

```
fork 仓库 → 创建分支 → 开发 → 提交 PR
    ↓
CI 自动编译（OKBS 编译平台）
    ↓
编译成功 → maintainer 审查
    ↓
审查通过 → 合并到主分支
```

## 注意事项

1. **保持 upstream 同步**：提交前先 rebase 到最新 upstream
   ```bash
   git fetch upstream
   git rebase upstream/<分支>
   ```

2. **提交信息规范**：
   - 格式：`[类型] 描述: 详细说明`
   - 类型：`Fix`/`Feature`/`Refactor` 等

3. **测试验证**：确保修改通过 CI 编译和基础测试

4. **License**：确保代码符合项目 License

## 参考资料

- [openKylin 源码包 git 工作流](https://gitee.com/openkylin/docs/blob/master/04_%E7%A4%BE%E5%8C%BA%E8%B4%A1%E7%8C%AE/%E5%BC%80%E5%8F%91%E6%8C%87%E5%8D%97/openKylin%E6%BA%90%E7%A0%81%E5%8C%85git%E5%B7%A5%E4%BD%9C%E6%B5%81.md)
- [openEuler 社区贡献指南](https://www.openeuler.org/zh/contribution/)
- [Linux 内核提交规范](https://www.kernel.org/doc/html/latest/process/submitting-patches.html)
