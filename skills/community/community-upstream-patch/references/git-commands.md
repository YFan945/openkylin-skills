# community-upstream-patch 参考资料

## 官方文档

- [openKylin 源码包 git 工作流](https://gitee.com/openkylin/docs/blob/master/04_%E7%A4%BE%E5%8C%BA%E8%B4%A1%E7%8C%AE/%E5%BC%80%E5%8F%91%E6%8C%87%E5%8D%97/openKylin%E6%BA%90%E7%A0%81%E5%8C%85git%E5%B7%A5%E4%BD%9C%E6%B5%81.md)
- [openKylin 源码自主选型构建流程](https://docs.openkylin.top/zh/04_%E7%A4%BE%E5%8C%BA%E8%B4%A1%E7%8C%AE/%E5%BC%80%E5%8F%91%E6%8C%87%E5%8D%97/openKylin%E6%BA%90%E7%A0%81%E8%87%AA%E4%B8%BB%E9%80%89%E5%9E%8B%E6%9E%84%E5%BB%BA%E6%B5%81%E7%A8%8B)

## 常用工具

### gbp（git-buildpackage）

```bash
# 安装
apt install git-buildpackage

# 导入上游版本
gbp import-orig <压缩包> \
  --no-merge \
  --pristine-tar \
  --upstream-branch=upstream

# 查看分支
gbp branch

# 构建
gbp buildpackage
```

### quilt

```bash
# 安装
apt install quilt

# 查看所有补丁
quilt series

# 添加新补丁
quilt new 001-fix-xxx.patch
quilt add <文件>
# ... 编辑文件 ...
quilt refresh

# 推送补丁
quilt push -a

# 弹出补丁
quilt pop -a
```

## 工作流程图

```
┌─────────────────────────────────────────────────────────────┐
│ 上游社区（Linux/OpenEuler/Debian）                          │
│   发布新版本源码                                            │
└────────────────────────┬────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────┐
│ openKylin 开发者                                            │
│  1. 下载/克隆上游新版本源码                                  │
│  2. 使用 gbp import-orig 导入到 upstream 分支               │
│  3. 筛选旧版本 patch，合并到新版本                           │
│  4. 更新 debian 目录文件                                     │
│  5. CI 编译验证                                             │
└────────────────────────┬────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────┐
│ 如有通用修改，可提交回上游社区                               │
│  - 生成 patch 文件                                          │
│  - 按上游社区流程提交（邮件/PR）                            │
└─────────────────────────────────────────────────────────────┘
```

## 分支对应关系

| native 分支 | quilt 分支 |
|------------|-----------|
| yhkylin/v101 | packaging/yhkylin/v101 |
| openkylin/yangtze | packaging/openkylin/yangtze |

CI 平台自动完成 native → quilt 的同步。
