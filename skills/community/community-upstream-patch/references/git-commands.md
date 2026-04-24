# community-upstream-patch 参考资料

## 官方文档

- [openKylin 源码包 git 工作流](https://gitee.com/openkylin/docs/blob/master/04_%E7%A4%BE%E5%8C%BA%E8%B4%A1%E7%8C%AE/%E5%BC%80%E5%8F%91%E6%8C%87%E5%8D%97/openKylin%E6%BA%90%E7%A0%81%E5%8C%85git%E5%B7%A5%E4%BD%9C%E6%B5%81.md)
- [openEuler 社区贡献指南](https://www.openeuler.org/zh/contribution/)

## Git 命令参考

### 基础命令

```bash
# 查看分支
git branch -a

# 查看远程仓库
git remote -v

# 添加远程仓库
git remote add upstream <上游仓库URL>
git remote add myfork <Fork仓库URL>

# 获取上游更新
git fetch upstream
```

### Patch 生成

```bash
# 生成单个 patch
git format-patch -1 HEAD

# 生成多个 patch
git format-patch -n HEAD~3..HEAD

# 生成带 cover letter 的 patch
git format-patch -1 --cover-letter -o /tmp/patches
```

### Patch 应用

```bash
# 应用单个 patch（保留 commit 信息）
git am /path/to/patch.patch

# 应用多个 patch
git am /path/to/patches/*.patch

# 仅检查 patch（不实际应用）
git apply --check /path/to/patch.patch

# 应用 patch（不保留 commit 信息）
git apply /path/to/patch.patch
```

### Quilt 命令

```bash
# 查看所有补丁
quilt series

# 添加新补丁
quilt new 001-fix-xxx.patch

# 编辑文件
quilt edit src/file.c

# 刷新补丁
quilt refresh

# 推送补丁到当前分支
quilt push -a
```

## 分支类型说明

| 分支类型 | 用途 | 说明 |
|---------|------|------|
| upstream | 同步上游 | 只读，接收上游更新 |
| native | 自主开发 | openKylin 特有功能开发 |
| quilt | 打包分支 | 存放 debian/patches |
| patch-queue | 补丁管理 | 由 quilt 管理 |
