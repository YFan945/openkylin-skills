---
name: filesystem
description: Advanced filesystem operations covering everything a file manager can do - listing, searching, batch processing, directory analysis, GNOME GIO/GVFS virtual filesystem management, plus archive/compression, permissions, links, disk/devices, checksums, and standard-folder navigation. Supports recursive search, file type filtering, size analysis, batch operations (copy/move/delete/rename), trash/recycle bin control (list/restore/empty trash, trash://), recent files (recent://), virtual locations (smb://, sftp://, mtp://), compress/extract archives (zip/tar/7z/gz/bz2/xz/zst), create files/folders/symlinks, change permissions/ownership (chmod/chown), identify file types, copy full paths, check disk usage and mounted devices, compute/verify checksums, find duplicate files, compare files, and modify timestamps. Use when you need to: browse/list directories, search files by name or content, analyze structures/sizes, do batch file ops; manage trash (move to trash, restore deleted, empty trash, view original paths); list recently used files; access network/mounted locations; query attributes/MIME types; open files with default apps; compress or extract archives; set permissions/ownership; create symlinks; navigate to standard folders (Downloads/Documents/Desktop); inspect disks and devices; verify file integrity; find duplicates; or diff files. Keywords: 文件管理器, file manager, 回收站, 垃圾箱, trash, recycle bin, 还原/恢复删除文件, restore deleted, 清空回收站, empty trash, 最近文件, recent files, recent://, trash://, gio, gvfs, 虚拟位置, MIME 类型, 挂载, 压缩, 解压, 归档, zip, tar, 7z, 权限, chmod, chown, 软链接/快捷方式, symlink, 磁盘空间, 设备, df, lsblk, 校验和, checksum, sha256, 重复文件, 复制路径, 新建文件夹, 下载/文档/桌面目录.
---

# Filesystem Operations

文件系统操作工具，提供目录列表、内容搜索、批量处理、目录分析，以及基于 GNOME **gio / GVFS** 的虚拟文件系统操作（回收站控制、最近文件 `recent://`、网络/挂载位置等）。

> 说明：本技能包含两类工具：
> 1. **传统 Unix 工具**（`ls` / `find` / `grep` / `cp` / `mv` / `rm` 等）——用于普通本地文件系统操作。
> 2. **GIO 工具**（`gio` 命令）——用于**回收站（trash://）**、**最近文件（recent://）**、以及 SMB/SFTP/MTP 等虚拟位置。当任务涉及“回收站/垃圾箱/还原删除/最近打开的文件/网络位置”时，**优先使用 `gio`**（见下方「GIO 虚拟文件系统操作」章节）。

## 快速开始

### 列出目录
```bash
# 列出当前目录
ls -la

# 递归列出目录树
find . -type f -name "*.md" | head -20

# 按类型过滤
find . -type f \( -name "*.md" -o -name "*.txt" \)
```

### 搜索文件
```bash
# 按名称搜索
find . -name "*keyword*"

# 按内容搜索
grep -r "keyword" . --include="*.md"

# 不区分大小写搜索
grep -ri "keyword" . --include="*.md"
```

### 分析目录
```bash
# 统计文件类型
find . -type f -name "*.md" | wc -l

# 查看目录大小
du -sh .

# 找出最大文件
find . -type f -exec ls -lh {} \; | sort -k5 -h | head -10
```

---

## 核心功能

### 1. 目录列表

**基础列表**：
```bash
ls -la                    # 详细列表
ls -lh                    # 人类可读大小
ls -lt                    # 按修改时间排序
ls -R                     # 递归列表
```

**高级列表**：
```bash
# 列出特定类型
find . -type f -name "*.md"

# 按深度列出
find . -maxdepth 2 -type f

# 排除特定目录
find . -type f -not -path "*/node_modules/*"
```

---

### 2. 文件搜索

**按名称搜索**：
```bash
# 精确匹配
find . -name "filename.md"

# 模式匹配
find . -name "*pattern*"

# 大小写不敏感
find . -iname "*pattern*"
```

**按内容搜索**：
```bash
# 基础搜索
grep -r "keyword" .

# 包含行号
grep -rn "keyword" .

# 只搜索特定文件
grep -r "keyword" . --include="*.md"

# 排除目录
grep -r "keyword" . --exclude-dir=node_modules
```

**正则表达式搜索**：
```bash
# 使用正则
grep -r "^## " . --include="*.md"

# 多个关键词
grep -r "key1\|key2" .

# 行首/行尾
grep -r "^关键词" .
grep -r "关键词$" .
```

---

### 3. 批量操作

**批量复制**：
```bash
# 复制特定类型
find . -name "*.md" -exec cp {} backup/ \;

# 复制到多个位置
for file in *.md; do cp "$file" dir1/ && cp "$file" dir2/; done
```

**批量移动**：
```bash
# 移动特定文件
find . -name "*.log" -exec mv {} logs/ \;

# 按条件移动
find . -type f -size +1M -exec mv {} large/ \;
```

**批量删除**：
```bash
# 删除特定类型
find . -name "*.tmp" -delete

# 删除空目录
find . -type d -empty -delete

# 删除旧文件
find . -type f -mtime +30 -delete
```

**批量重命名**：
```bash
# 使用 rename 命令
rename 's/old/new/' *.md

# 添加前缀
for file in *.md; do mv "$file" "prefix_$file"; done
```

---

### 4. 目录分析

**大小分析**：
```bash
# 总大小
du -sh .

# 各目录大小
du -h --max-depth=1 . | sort -hr

# 最大的文件
find . -type f -exec ls -lh {} \; | sort -k5 -hr | head -10
```

**文件类型统计**：
```bash
# 按扩展名统计
find . -type f -name "*.md" | wc -l

# 各类型统计
find . -type f -name "*.*" | sed 's/.*\.//' | sort | uniq -c
```

**目录结构分析**：
```bash
# 目录树
tree -L 2

# 递归深度
find . -type d | wc -l

# 文件分布
find . -type f | cut -d/ -f1-2 | sort | uniq -c
```

---

### 5. 文件信息查询

**文件详情**：
```bash
# 完整信息
stat filename

# 只看大小
ls -lh filename

# 只看时间
ls -lt filename
```

**文件内容预览**：
```bash
# 头部
head -20 filename

# 尾部
tail -20 filename

# 随机行
shuf -n 10 filename

# 字符数
wc -c filename

# 行数
wc -l filename
```

---

## 6. GIO 虚拟文件系统操作（回收站 / 最近文件 / 网络位置）

`gio` 是 GNOME 提供的命令行工具，用于操作 **GVFS 虚拟文件系统**。它像 `ls`/`cp`/`mv`/`rm` 一样工作，但除了本地文件（`file://`）外，还能访问**回收站、最近文件、SMB/SFTP/MTP 等虚拟位置**。

### 何时使用 gio（识别信号）

当用户请求包含以下**任意关键词/意图**时，应使用 `gio` 而不是传统命令：

| 用户意图 / 关键词 | 使用的位置 / 命令 |
|---|---|
| 回收站、垃圾箱、trash、recycle bin | `trash://` / `gio trash` |
| 删除文件（可恢复的删除，而非彻底删除） | `gio trash 文件` |
| 还原/恢复删除的文件、找回误删文件 | `gio trash --restore` |
| 清空回收站、empty trash | `gio trash --empty` |
| 查看回收站里有什么、被删文件的原始位置 | `gio trash --list` |
| 最近文件、最近打开、recently used、recent | `recent://` |
| 打开文件（用默认应用） | `gio open` |
| 文件的 MIME 类型 / 默认打开程序 | `gio mime` / `gio info` |
| 访问 SMB / SFTP / 手机(MTP) / 网络共享 | `gio mount` + `smb://` 等 |

> ⚠️ **重要区别**：`gio trash 文件`（移到回收站，**可恢复**）vs `rm 文件` / `gio remove 文件`（**永久删除，不可恢复**）。用户说“删除”时若无“彻底/永久”限定，优先用 `gio trash` 更安全。

### gio 命令总览

```bash
gio list      # 列出位置内容（类似 ls）
gio info      # 显示文件/位置的详细信息与属性（类似 stat）
gio cat       # 输出文件内容（类似 cat）
gio copy      # 复制文件（类似 cp）
gio move      # 移动文件（类似 mv）
gio rename    # 重命名文件
gio remove    # 永久删除文件（不进回收站，类似 rm）
gio trash     # 移到回收站 / 还原 / 清空 / 列出
gio mkdir     # 创建目录
gio tree      # 树状列出目录
gio open      # 用默认应用打开文件
gio mime      # 查看/设置某 MIME 类型的默认处理程序
gio mount     # 挂载 / 卸载 / 列出位置（网络、设备）
gio monitor   # 监视文件/目录变化
gio save      # 从标准输入读取并保存
gio launch    # 从 .desktop 文件启动应用
gio set       # 设置文件属性
```

---

### 6.1 回收站管理（trash）

**移到回收站（可恢复的“删除”）**：
```bash
# 将文件/目录移入回收站
gio trash ~/桌面/no-need.txt

# 移动多个
gio trash file1.txt dir2/ *.log

# 忽略不存在的文件、从不提示
gio trash -f 不存在.txt
```

**列出回收站内容（含原始位置）**：
```bash
# 列出回收站中的文件及其原始路径（删除前所在位置）
gio trash --list

# 也可以像目录一样浏览回收站
gio list trash:///
gio list -l trash:///          # 长格式（含大小）
gio list -d trash:///          # 显示友好名称
```
输出示例（`gio trash --list`，左侧为回收站内 URI，右侧为原始路径）：
```
trash:///bigfile    /home/lza/桌面/bigfile
trash:///微信.desktop    /home/lza/桌面/微信.desktop
```

**查看某个回收站文件的详情（原始路径 + 删除时间）**：
```bash
gio info -a "trash::*,standard::*" "trash:///bigfile"
```
关键属性：
- `trash::orig-path` —— 删除前的原始完整路径
- `trash::deletion-date` —— 删除时间（如 `2026-06-01T15:28:19`）
- `standard::target-uri` —— 实际存放位置（`~/.local/share/Trash/files/...`）

**还原（恢复）文件到原始位置**：
```bash
# 还原回收站中的指定文件到它被删除前的位置（必要时自动创建目录）
gio trash --restore "trash:///bigfile"

# 若原路径已存在同名文件，默认不覆盖；加 -f 强制覆盖
gio trash --restore -f "trash:///bigfile"
```
> 提示：`--restore` 需要传入回收站内的 URI（形如 `trash:///名称`），可先用 `gio trash --list` 或 `gio list -u trash:///` 获取。

**清空回收站（永久删除，不可恢复）**：
```bash
# ⚠️ 危险：彻底删除回收站内所有内容
gio trash --empty
```

---

### 6.2 最近文件（recent://）

`recent://` 是记录用户最近打开/使用文件的虚拟位置（对应文件管理器里的「最近」）。

`gio info recent:///` 的输出示例：
```
显示名称：最近
名称：/
类型：directory
uri：recent:///
```

**列出最近使用的文件**：
```bash
# 列出最近文件（返回的是 recent:// 下的内部 ID）
gio list recent:///

# 显示友好的文件名（推荐，更易读）
gio list -d recent:///

# 长格式：ID + 大小 + 类型
gio list -l recent:///

# 显示完整 URI
gio list -u recent:///
```
`gio list -d recent:///` 输出示例：
```
box-key.txt
test.txt
专利交底书.docx
ai解释.txt
```

**同时获取显示名与类型**：
```bash
gio list -a "standard::display-name,standard::content-type" recent:///
```

**获取某个最近文件的真实本地路径**（关键：`standard::target-uri`）：
```bash
# 先取第一个 recent 项的 URI，再查它指向的真实文件
item="$(gio list -u recent:/// | head -1)"
gio info -a "standard::target-uri,recent::modified" "$item"
```
关键属性：
- `standard::target-uri` —— 最近文件指向的**真实路径**（如 `file:///home/lza/box-key.txt`），需要读取/打开真实文件时使用它。
- `standard::display-name` —— 友好显示名。
- `recent::modified` —— 最近使用时间（Unix 时间戳）。

**典型场景：打开最近使用的第一个文件**：
```bash
target="$(gio info -a standard::target-uri "$(gio list -u recent:/// | head -1)" \
  | awk -F': ' '/target-uri/{print $2}')"
gio open "$target"
```

---

### 6.3 虚拟位置（URI schemes）

`gio` 通过 URI 前缀访问不同位置，可与 `list`/`info`/`copy` 等大多数子命令组合：

| URI 方案 | 含义 |
|---|---|
| `file:///path` | 本地文件（默认） |
| `trash:///` | 回收站 |
| `recent:///` | 最近使用的文件 |
| `computer:///` | 本机（磁盘/设备总览） |
| `network:///` | 网络邻居 |
| `smb://server/share/` | Windows/Samba 共享 |
| `sftp://user@host/path` | SFTP/SSH 远程 |
| `ftp://host/path` | FTP |
| `mtp://` / `gphoto2://` | 手机 / 相机（MTP/PTP） |
| `dav://` / `davs://` | WebDAV |

**挂载与浏览网络位置**：
```bash
# 挂载 SMB 共享（会按需提示认证；-a 匿名）
gio mount smb://192.168.1.10/share

# 列出已挂载的位置
gio mount -l

# 浏览远程目录
gio list smb://192.168.1.10/share/

# 从远程复制到本地
gio copy smb://192.168.1.10/share/report.pdf ~/下载/

# 卸载
gio mount -u smb://192.168.1.10/share
```

---

### 6.4 gio 常用文件操作

```bash
# 查看信息（含全部属性用 "*"，或指定命名空间如 unix、standard）
gio info file.txt
gio info -a "*" file.txt
gio info -f .                       # 文件系统信息（容量等）

# 列出（-h 显示隐藏文件，-l 长格式，-u 完整 URI）
gio list -h -l ~/文档/

# 复制 / 移动（-p 显示进度，-i 覆盖前提示，--preserve 保留属性）
gio copy -p src.iso ~/备份/
gio move -i a.txt b.txt

# 重命名
gio rename old.txt new.txt

# 创建目录（-p 递归创建父目录）
gio mkdir -p ~/项目/新建/子目录

# 树状列出（-h 含隐藏）
gio tree ~/项目/

# 输出内容
gio cat file.txt

# 从标准输入保存到文件（-a 追加，-b 备份）
echo "内容" | gio save note.txt

# ⚠️ 永久删除（不进回收站，等价 rm；日常删除建议用 gio trash）
gio remove tmp.txt
```

**打开文件 / 处理 MIME 类型**：
```bash
# 用默认应用打开
gio open report.pdf
gio open https://example.com

# 查看某 MIME 类型的可用/默认处理程序
gio mime application/pdf

# 设置默认处理程序（用 .desktop 文件名）
gio mime application/pdf org.gnome.Evince.desktop
```

**监视文件/目录变化**：
```bash
# 监视目录内的增删改
gio monitor ~/下载/

# 监视挂载事件（U 盘插拔等）
gio monitor -m
```

---

### 6.5 gio 实战场景速查

```bash
# 场景：把误删文件从回收站找回
gio trash --list                                  # 1) 找到目标及原始路径
gio trash --restore "trash:///我的文档.docx"       # 2) 还原到原位置

# 场景：安全清理桌面（可反悔）
gio trash ~/桌面/*.tmp                             # 进回收站而非直接删除

# 场景：确认回收站占用后清空
gio list -l trash:///                             # 查看内容与大小
gio trash --empty                                 # 确认后清空

# 场景：找到最近编辑的文档并打开
gio list -d recent:///                            # 看最近文件名
gio open "$(gio info -a standard::target-uri \
  "$(gio list -u recent:/// | head -1)" \
  | awk -F': ' '/target-uri/{print $2}')"

# 场景：从最近文件里筛选出所有 docx 的真实路径
for u in $(gio list -u recent:///); do
  gio info -a "standard::content-type,standard::target-uri" "$u" \
    | awk -F': ' '/target-uri/{p=$2} /content-type/{c=$2} END{if(c ~ /wordprocessing|docx/) print p}'
done
```

---

## 7. 文件管理器场景增强（覆盖右键菜单/侧边栏常见操作）

以下补充「像图形文件管理器一样」的高频操作。先看意图映射，快速定位到对应命令：

| 文件管理器里的操作 / 用户说法 | 使用命令 | 小节 |
|---|---|---|
| 去下载/文档/桌面/图片目录、侧边栏书签 | `xdg-user-dir` | 7.1 |
| 新建文件夹、新建文件、快捷方式 | `mkdir` / `touch` / `ln -s` | 7.2 |
| 压缩成 zip、打包、"压缩到…" | `zip` / `tar` / `7z` | 7.3 |
| 解压、提取、"提取到此处" | `unzip` / `tar -x` / `7z x` | 7.3 |
| 属性→权限、改权限、可执行、改所有者 | `chmod` / `chown` | 7.4 |
| 这是什么类型的文件、真实格式 | `file` / `gio info` | 7.5 |
| 复制路径、复制完整路径 | `realpath` / `readlink -f` | 7.6 |
| 磁盘空间、可用容量、有哪些盘/设备 | `df` / `lsblk` / `du` | 7.7 |
| 校验下载完整性、MD5/SHA256 | `sha256sum` / `md5sum` | 7.8 |
| 找重复文件、清理重复 | `sha256sum`+去重 / `fdupes` | 7.9 |
| 比较两个文件/版本差异 | `diff` / `cmp` | 7.10 |
| 星标/收藏、自定义元数据 | `gio set metadata::*` | 7.11 |
| 改文件的修改时间 | `touch -d` / `touch -t` | 7.12 |
| 复制大目录、镜像、增量备份同步 | `rsync -a` | 7.13 |

---

### 7.1 标准位置导航（侧边栏书签 / 常用文件夹）

图形文件管理器侧边栏里的「下载、文档、桌面、图片…」对应 XDG 用户目录，用 `xdg-user-dir` 获取（可移植，跨语言环境；本机返回中文目录名）：
```bash
xdg-user-dir DESKTOP        # 桌面
xdg-user-dir DOWNLOAD       # 下载
xdg-user-dir DOCUMENTS      # 文档
xdg-user-dir MUSIC          # 音乐
xdg-user-dir PICTURES       # 图片
xdg-user-dir VIDEOS         # 视频
xdg-user-dir PUBLICSHARE    # 公共
xdg-user-dir TEMPLATES      # 模板

# 典型用法：进入下载目录并列出
cd "$(xdg-user-dir DOWNLOAD)" && ls -lh
# 把文件移动到文档目录
mv report.pdf "$(xdg-user-dir DOCUMENTS)/"
```

---

### 7.2 新建（文件夹 / 文件 / 快捷方式）

```bash
# 新建文件夹（-p 一次建多层）
mkdir 新建文件夹
mkdir -p 项目/src/utils

# 新建空文件
touch note.txt

# 符号链接 = 图形界面的“快捷方式/链接”
ln -s /真实/路径/target.txt 链接名.txt      # 指向文件
ln -s "$(xdg-user-dir DOWNLOAD)" ~/下载快捷    # 指向目录

# 硬链接（同一份数据的第二个名字，同盘有效）
ln target.txt hardlink.txt

# 查看链接指向
ls -l 链接名.txt        # 显示 -> 目标
readlink -f 链接名.txt  # 解析出最终真实路径
```

---

### 7.3 压缩与解压（右键“压缩 / 提取”）

**创建压缩包**：
```bash
# zip（最通用，兼容 Windows）
zip -r archive.zip 目录/ 文件.txt        # 打包目录+文件
zip -r -e secret.zip 私密/               # -e 加密码

# tar.gz（Linux 常用）
tar -czvf archive.tar.gz 目录/           # 打包并 gzip 压缩
tar -cJvf archive.tar.xz 目录/           # xz（压缩率更高）
tar -cjvf archive.tar.bz2 目录/          # bzip2
tar --zstd -cvf archive.tar.zst 目录/    # zstd（速度快）

# 7z（高压缩率，跨平台）
7z a archive.7z 目录/                    # 添加
7z a -p archive.7z 目录/                 # 加密码
```

**查看压缩包内容（不解压）**：
```bash
unzip -l archive.zip
tar -tzvf archive.tar.gz
7z l archive.7z
```

**解压 / 提取**：
```bash
# zip
unzip archive.zip                  # 解压到当前目录
unzip archive.zip -d 目标目录/      # 提取到指定目录

# tar（-x 解包；.gz/.xz/.bz2/.zst 会自动识别，也可显式）
tar -xzvf archive.tar.gz
tar -xzvf archive.tar.gz -C 目标目录/
tar -xf archive.tar.zst            # zstd（需 tar 支持）

# 7z
7z x archive.7z                    # 保留目录结构提取
7z x archive.7z -o目标目录/         # 提取到指定目录（-o 后无空格）

# 单个 gzip/bzip2/xz 文件
gunzip file.gz                     # 或 gzip -d
xz -d file.xz
```

---

### 7.4 权限与所有权（属性 → 权限标签页）

```bash
# 查看权限
ls -l file.txt          # 如 -rw-r--r--
stat file.txt

# 数字模式
chmod 644 file.txt      # 拥有者读写，其他只读
chmod 755 script.sh     # 常用于可执行文件/目录
chmod 600 secret.key    # 仅拥有者可读写
chmod -R 755 目录/       # 递归

# 符号模式
chmod +x script.sh      # 添加可执行（“允许作为程序执行”）
chmod -x file           # 去掉可执行
chmod u+rw,go-rwx file  # 精细控制

# 更改所有者/用户组（通常需 sudo）
sudo chown user file
sudo chown user:group file
sudo chown -R user:group 目录/
```

---

### 7.5 文件类型识别与预览（图标 / “类型”列）

```bash
# 识别真实类型（不看扩展名，看内容）
file photo               # 可能显示 JPEG image data...
file -i document         # 输出 MIME 类型，如 text/plain; charset=utf-8

# gio 视角的内容类型
gio info -a "standard::content-type,standard::size" file

# 快速预览
head -20 file.txt        # 文本头部
xxd file | head          # 二进制十六进制预览
```

---

### 7.6 复制路径 / 定位（“复制完整路径”）

```bash
realpath file.txt              # 绝对真实路径（解析软链接）
readlink -f 链接.txt            # 同上，解析到最终目标
realpath --relative-to=. file  # 相对路径

dirname /a/b/c.txt             # -> /a/b（所在目录）
basename /a/b/c.txt            # -> c.txt（文件名）
basename /a/b/c.txt .txt       # -> c（去扩展名）

# 在文件管理器中打开某文件所在目录
gio open "$(dirname "$(realpath file.txt)")"
```

---

### 7.7 磁盘、设备与容量（侧边栏“其它位置 / 驱动器”）

```bash
# 磁盘空间总览（人类可读）
df -h
df -h .                  # 当前目录所在分区

# 块设备/分区/挂载点/U盘
lsblk
lsblk -f                 # 含文件系统类型与挂载点

# 目录占用（哪个文件夹最占空间）
du -sh *                 # 当前目录下各项大小
du -h --max-depth=1 . | sort -hr

# 已挂载的 GVFS/网络位置（见 6.3）
gio mount -l
```

---

### 7.8 完整性校验（下载校验 / 生成校验和）

```bash
# 生成校验和
sha256sum file.iso
md5sum file.iso

# 校验（对照官方给出的 .sha256 文件）
sha256sum -c file.iso.sha256

# 为整个目录生成清单并校验
find . -type f -exec sha256sum {} \; > checksums.txt
sha256sum -c checksums.txt
```

---

### 7.9 查找重复文件（存储清理）

```bash
# 若已安装 fdupes（推荐，需自行安装：apt/dnf install fdupes）
fdupes -r 目录/          # 递归列出重复
fdupes -rdN 目录/        # 自动保留第一个、删除其余（谨慎）

# 无 fdupes 时的通用替代：按内容哈希找重复
find 目录/ -type f -exec sha256sum {} \; \
  | sort | uniq -w64 -D
# uniq -w64 -D：按前 64 位哈希分组，只输出重复项
```

---

### 7.10 文件比较（版本差异）

```bash
diff file1 file2               # 逐行差异
diff -u old new                # 统一 diff 格式
diff -r dir1/ dir2/            # 递归比较两个目录
cmp file1 file2                # 判断是否逐字节相同（二进制友好）
```

---

### 7.11 星标 / 收藏与自定义元数据

`gio` 可给文件写入自定义元数据（复制时保留、移动时随行）。GNOME Files 的“星标/收藏”在部分版本通过元数据或 `starred://` 位置实现（**注意：具体键与 `starred://` 支持取决于桌面环境和 GVFS 版本，本机 `starred://` 不可用**）：
```bash
# 写入自定义元数据
gio set file.txt metadata::my-note "重要"

# 读取（元数据在 metadata 命名空间）
gio info -a "metadata::*" file.txt

# 删除某元数据
gio set -d file.txt metadata::my-note

# 部分环境的星标（若支持）
gio set file.txt metadata::starred true
```

---

### 7.12 修改时间戳（“修改日期”）

```bash
touch file.txt                       # 更新为当前时间
touch -d "2026-01-01 10:00" file     # 指定日期时间
touch -t 202601011000.00 file        # [[CC]YY]MMDDhhmm[.ss] 格式
touch -r ref.txt file                # 复制 ref.txt 的时间戳
```

---

### 7.13 目录同步 / 备份（复制大目录 / 镜像）

`rsync` 比 `cp` 更适合大目录、断点续传、增量与镜像：
```bash
# 复制并保留属性、显示进度
rsync -ah --progress 源目录/ 目标目录/

# 增量同步（只传变化的部分）
rsync -ah --update 源/ 备份/

# 镜像（让目标与源完全一致，会删除目标多余文件——谨慎）
rsync -ah --delete 源/ 备份/

# 排除某些文件
rsync -ah --exclude='*.tmp' --exclude='node_modules' 源/ 备份/
```
> 注意路径尾部 `/`：`源/` 表示“把源里的内容”复制进目标；`源`（无斜杠）表示“把源这个目录本身”放进目标。

---

## 实用工具

### tree 命令
```bash
# 安装
brew install tree

# 使用
tree -L 2 -I 'node_modules|__pycache__'
```

### fd 命令（快速查找）
```bash
# 安装
brew install fd

# 使用
fd "pattern" /path
fd -e md .    # 只找 md 文件
fd -t f .       # 只找文件
```

### ripgrep 命令（快速搜索）
```bash
# 安装
brew install ripgrep

# 使用
rg "keyword" .
rg -t md "keyword" .
rg -i "keyword" .          # 不区分大小写
rg --type md "pattern" .
```

---

## 最佳实践

### 1. 搜索优化
- 使用 `fd` 或 `ripgrep` 替代 `find` 和 `grep`（更快）
- 先缩小搜索范围，再进行深度搜索
- 使用文件类型过滤减少搜索时间

### 2. 批量操作安全
- 操作前先用 `--dry-run` 查看会发生什么
- 批量删除前先列出文件确认
- 重要操作前先备份

### 3. 目录分析
- 使用 `-max-depth` 限制递归深度
- 使用 `-size` 过滤大文件
- 使用 `-mtime` 按时间筛选

### 4. GIO 使用建议
- **优先用 `gio trash` 代替 `rm`**：可恢复，误删有救；只有明确要“永久/彻底删除”才用 `rm` / `gio remove`。
- 访问**回收站、最近文件、网络位置**时用 `gio`（`trash://` / `recent://` / `smb://`），不要用 `find`/`ls`（它们看不到这些虚拟位置）。
- 处理 `recent://` 时，**最终要读/打开真实文件请用 `standard::target-uri`**，而不是 recent 内部 ID。
- 用 `gio list -d`（显示名）比默认的内部 ID 更易读，适合展示给用户。

---

## 常见任务

### 查找并处理 Markdown 文件
```bash
# 查找所有 md 文件
find . -name "*.md" -type f

# 统计 md 文件数量
find . -name "*.md" | wc -l

# 列出最大的 md 文件
find . -name "*.md" -exec ls -lh {} \; | sort -k5 -hr | head -5
```

### 搜索并替换内容
```bash
# 搜索所有匹配项
grep -rn "old_text" . --include="*.md"

# 替换（使用 sed）
find . -name "*.md" -exec sed -i '' 's/old_text/new_text/g' {} \;
```

### 清理临时文件
```bash
# 删除 .tmp 文件
find . -name "*.tmp" -delete

# 删除空目录
find . -type d -empty -delete

# 删除 30 天前的日志
find . -name "*.log" -mtime +30 -delete
```

---

## 安全提醒

⚠️ **批量操作前先确认**：
- 列出要操作的文件
- 确认不会误删重要文件
- 考虑先备份

⚠️ **删除操作不可逆**：
- `rm` 和 `gio remove` 删除后无法恢复
- 大批量删除前仔细检查
- 考虑使用 `rm -i` 交互式删除
- **优先用 `gio trash`（进回收站，可还原）** 代替直接 `rm`

⚠️ **清空回收站不可逆**：
- `gio trash --empty` 会永久删除回收站内所有文件
- 执行前先 `gio trash --list` 确认内容
- 需要保留的文件先用 `gio trash --restore` 还原

⚠️ **权限注意**：
- 某些操作可能需要 sudo
- 系统目录操作要谨慎
- 考虑文件权限问题
- `chmod -R` / `chown -R` 递归改权限影响面大，先确认目标目录

⚠️ **镜像/去重操作要当心**：
- `rsync --delete` 会删除目标中源没有的文件，先用 `-n`（`--dry-run`）预演
- `fdupes -rdN` 会自动删重复文件，务必先不带删除参数确认结果

⚠️ **解压来源要可信**：
- 解压前先 `unzip -l` / `tar -tf` 查看内容，避免路径穿越或覆盖
- 加密压缩包妥善保管密码
