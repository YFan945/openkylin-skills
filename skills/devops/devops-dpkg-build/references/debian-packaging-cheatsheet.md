# Debian / openKylin 打包速查

## debian/ 目录最小集合

| 文件 | 必需 | 作用 |
|------|------|------|
| `debian/control` | ✅ | 源码包与二进制包元数据（Source、Maintainer、Build-Depends、Package、Architecture、Description） |
| `debian/changelog` | ✅ | 版本历史；首行决定包名、版本、目标发行版 |
| `debian/rules` | ✅ | 可执行 Makefile，通常为 `%:\n\tdh $@` |
| `debian/copyright` | 建议 | 许可证声明（DEP-5 格式） |
| `debian/source/format` | 建议 | `3.0 (quilt)`（有上游 tar 包）或 `3.0 (native)`（原生包） |
| `debian/*.install` | 按需 | 指定文件装到哪个二进制包 |
| `debian/patches/series` | quilt 按需 | 补丁顺序 |

## changelog 首行与签名行

```
kylin-hello (1.0.0-ok1) nile; urgency=medium

  * Initial release.

 -- Zhang San <zhangsan@example.com>  Thu, 08 Oct 2026 10:00:00 +0800
```

- 签名行以 **一个空格 + `--`** 开头，邮箱后是 **两个空格** 再接 RFC 2822 日期。
- 推荐用 `dch -i` / `dch -v 1.0.1-ok1` 编辑（devscripts 包）。
- openKylin 常见版本后缀 `okN`；系列名如 `yangtze`（1.0）、`nile`（2.0）、`huanghe`（OKBS 开发系列），以社区当期要求为准。

## dpkg-buildpackage 常用参数

| 参数 | 含义 |
|------|------|
| `-us -uc` | 不签名源码包与 .changes（本地构建默认） |
| `-b` / `-B` / `-A` | 全部二进制 / 仅架构相关 / 仅架构无关 |
| `-S` | 仅源码包 |
| `-jN` | 并行编译 |
| `-d` | 不检查构建依赖（不推荐） |
| `DEB_BUILD_OPTIONS=nocheck` | 跳过测试 |
| `DEB_BUILD_OPTIONS=parallel=N` | 由 dh 传递并行度 |

## 常用辅助命令

```bash
dpkg-checkbuilddeps            # 检查构建依赖
sudo apt build-dep ./          # 按 debian/control 安装构建依赖
dpkg-source --commit           # 把对上游源码的改动保存为 quilt 补丁
dpkg-deb -c ../xxx.deb         # 查看 deb 内容
dpkg-deb -I ../xxx.deb         # 查看 deb 元数据
lintian -i ../xxx.changes      # 规范检查
```

## 失败分类（scripts/main.py 内置）

构建依赖缺失、rules 不可执行、缺少 orig 源码包、源码改动未生成补丁、二进制文件变更无法表示、changelog 格式错误、debhelper compat 配置错误、缺少头文件、链接错误、安装清单与实际文件不符、共享库依赖解析失败、测试失败、磁盘空间不足、内存不足、签名失败、构建依赖检查失败、编译/Make 错误。

## 参考

- Debian 新维护者手册 / Debian Policy Manual
- `man dpkg-buildpackage`、`man dh`、`man deb-changelog`
- openKylin 社区打包规范（以 openKylin 官方文档与 SIG 要求为准）
