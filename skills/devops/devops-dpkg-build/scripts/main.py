#!/usr/bin/env python3
# SPDX-License-Identifier: MulanPSL-2.0
# Copyright (c) 2026 openKylin Community contributors
# devops-dpkg-build is licensed under Mulan PSL v2.
# You can use this software according to the terms and conditions of the Mulan PSL v2.
# You may obtain a copy of Mulan PSL v2 at: http://license.coscl.org.cn/MulanPSL2
# THIS SOFTWARE IS PROVIDED ON AN "AS IS" BASIS, WITHOUT WARRANTIES OF ANY KIND.
"""
devops-dpkg-build —— openKylin dpkg-buildpackage 编译打包自动化脚本

子命令：
  check     <srcdir>   预检 debian/ 目录（control/changelog/rules/format/补丁/构建依赖/工具链）
  build     <srcdir>   执行 dpkg-buildpackage（--dry-run 只预演不编译），捕获日志并总结成败
  analyze   <logfile>  分析已有构建日志，归类失败原因并给出修复建议
  scaffold  <srcdir>   为没有 debian/ 的项目生成最小可用打包模板（已存在则拒绝覆盖）

退出码：0 成功；1 构建失败；2 预检存在错误；3 参数或环境错误
只依赖 Python 3 标准库，不读取、不保存任何密钥；默认 -us -uc 不签名。
"""
import argparse
import datetime as _dt
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
CONFIG_PATH = SKILL_DIR / "config.json"

DEFAULT_SETTINGS = {
    "log_dir": "~/.local/state/openkylin-skills/devops-dpkg-build",
    "default_mode": "binary",
    "jobs": 0,
    "build_timeout_sec": 7200,
    "tail_lines": 40,
    "known_series": ["yangtze", "nile", "huanghe"],
    "min_debhelper_compat": 10,
    "run_lintian": False,
}

MODE_FLAGS = {
    "binary": ["-b"],   # 二进制包（arch any + all），最常用，本地验证首选
    "any": ["-B"],      # 仅架构相关包
    "all": ["-A"],      # 仅架构无关包
    "source": ["-S"],   # 仅源码包（上传 OKBS / 提交审核前使用）
    "full": [],         # 源码 + 二进制
}

# (正则, 分类, 修复建议)
FAILURE_PATTERNS = [
    (r"(?i)Unmet build dependencies:?(.*)", "构建依赖缺失",
     "在源码目录执行 `sudo apt build-dep ./`（或用 linux-apt 技能安装缺失包），再重新构建"),
    (r"debian/rules.*(not executable|Permission denied)", "rules 不可执行",
     "执行 `chmod +x debian/rules`"),
    (r"no upstream tarball found|can't build with source format '3\.0 \(quilt\)'", "缺少 orig 源码包",
     "把上游 tar 包放到上级目录并命名为 <源码名>_<上游版本>.orig.tar.xz；或仅本地验证时用 --mode binary"),
    (r"aborting due to unexpected upstream changes|local changes detected", "源码改动未生成补丁",
     "用 `dpkg-source --commit` 生成补丁，或改用 `3.0 (native)` 格式（仅限原生包）"),
    (r"cannot represent change to .*binary file", "二进制文件变更无法表示",
     "在 debian/source/include-binaries 中登记该二进制文件，或从源码树移除"),
    (r"dpkg-parsechangelog: (error|warning)|badly formatted (heading|trailer) line", "changelog 格式错误",
     "检查 debian/changelog 首行格式与签名行（ -- 姓名 <邮箱>  RFC2822 日期），推荐用 dch 编辑"),
    (r"(Compatibility levels before \d+ are no longer supported|debhelper compat level specified both)", "debhelper compat 配置错误",
     "只保留一种声明：control 中 `debhelper-compat (= 13)` 或 debian/compat，二者不可并存"),
    (r"fatal error: (\S+): No such file or directory", "缺少头文件",
     "找到提供该头文件的 -dev 包（apt-file search <头文件>），补进 Build-Depends 并安装"),
    (r"undefined reference to", "链接错误",
     "检查是否缺少库依赖（Build-Depends 中的 -dev 包）或链接参数顺序"),
    (r"dh_missing: (error|warning)|dh_install: .*(missing files|missing-files)|cp: cannot stat", "安装清单与实际文件不符",
     "检查 debian/*.install 路径是否与 debian/tmp 实际产物一致"),
    (r"dpkg-shlibdeps: error", "共享库依赖解析失败",
     "检查私有库路径，必要时在 rules 中 override_dh_shlibdeps 添加 -l 参数"),
    (r"dh_auto_test: error|make\[\d+\]: \*\*\* \[.*(check|test)", "测试失败",
     "先修复测试；仅本地排查时可加 --nocheck（DEB_BUILD_OPTIONS=nocheck）"),
    (r"No space left on device", "磁盘空间不足",
     "清理磁盘（可用 linux-apt health / apt clean）后重试"),
    (r"(virtual memory exhausted|Killed signal terminated program|cannot allocate memory)", "内存不足",
     "降低并行度（--jobs 1 或 2）或增加内存/交换空间"),
    (r"(secret key not available|No secret key|signfile)", "签名失败",
     "本地构建请保持 -us -uc 不签名；正式签名在受信任环境中由维护者手动完成"),
    (r"dpkg-checkbuilddeps: error", "构建依赖检查失败", "按提示安装缺失构建依赖"),
    (r"make(\[\d+\])?: \*\*\* .*Error \d+", "编译/Make 错误",
     "查看日志中第一个 error 位置定位源码问题（错误摘录已列出）"),
]


def load_settings():
    settings = dict(DEFAULT_SETTINGS)
    try:
        with open(CONFIG_PATH, encoding="utf-8") as f:
            settings.update(json.load(f).get("settings", {}))
    except (OSError, ValueError):
        pass
    return settings


def run(cmd, cwd=None, timeout=300, env=None):
    """执行命令并返回 (退出码, 合并输出)。命令不存在返回 127。"""
    try:
        p = subprocess.run(cmd, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                           text=True, timeout=timeout, env=env)
        return p.returncode, p.stdout
    except FileNotFoundError:
        return 127, f"command not found: {cmd[0]}"
    except subprocess.TimeoutExpired as e:
        return 124, (e.stdout or "") if isinstance(e.stdout, str) else "timeout"


def c_env(extra=None):
    env = dict(os.environ)
    env["LC_ALL"] = "C"
    env["LANG"] = "C"
    if extra:
        env.update(extra)
    return env


# ----------------------------------------------------------------- 解析 debian/
def parse_changelog(path):
    try:
        first = path.read_text(encoding="utf-8", errors="replace").splitlines()[0]
    except (OSError, IndexError):
        return None
    m = re.match(r"^(\S+) \(([^)]+)\) ([^;]+);\s*urgency=(\S+)", first)
    if not m:
        return {"raw": first, "valid": False}
    return {"source": m.group(1), "version": m.group(2), "distribution": m.group(3).strip(),
            "urgency": m.group(4), "valid": True}


def parse_control(path):
    info = {"source": None, "packages": [], "build_depends": "", "standards_version": None,
            "maintainer": None}
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None
    # 合并续行
    fields = []
    for line in text.splitlines():
        if line.startswith("#"):
            continue
        if line[:1] in (" ", "\t") and fields:
            fields[-1] += " " + line.strip()
        elif line.strip():
            fields.append(line.strip())
        else:
            fields.append("")
    for fld in fields:
        if ":" not in fld:
            continue
        k, v = fld.split(":", 1)
        k, v = k.strip().lower(), v.strip()
        if k == "source":
            info["source"] = v
        elif k == "package":
            info["packages"].append(v)
        elif k in ("build-depends", "build-depends-arch", "build-depends-indep"):
            info["build_depends"] += " " + v
        elif k == "standards-version":
            info["standards_version"] = v
        elif k == "maintainer":
            info["maintainer"] = v
    return info


def upstream_version(version):
    v = version.split(":", 1)[1] if ":" in version else version
    return v.rsplit("-", 1)[0] if "-" in v else v


# ----------------------------------------------------------------- check
def check_source(srcdir, settings, mode="binary"):
    src = Path(srcdir).resolve()
    deb = src / "debian"
    items = []

    def add(level, cid, msg, hint=""):
        items.append({"level": level, "id": cid, "msg": msg, "hint": hint})

    meta = {"srcdir": str(src)}
    if not src.is_dir():
        add("error", "srcdir", f"源码目录不存在：{src}")
        return items, meta
    if not deb.is_dir():
        add("error", "debian-dir", "未找到 debian/ 目录，无法用 dpkg-buildpackage 构建",
            "如需从零打包，可执行 `main.py scaffold <srcdir> --name <包名> --version <版本>` 生成模板")
        return items, meta

    for name, level in (("control", "error"), ("changelog", "error"), ("rules", "error"),
                        ("copyright", "warn"), ("source/format", "warn")):
        if (deb / name).exists():
            add("ok", f"file-{name}", f"debian/{name} 存在")
        else:
            add(level, f"file-{name}", f"缺少 debian/{name}",
                "source/format 缺失时默认按 1.0 格式处理，建议显式写 `3.0 (quilt)` 或 `3.0 (native)`"
                if name == "source/format" else "参考 references/debian-packaging-cheatsheet.md 补齐")

    rules = deb / "rules"
    if rules.exists():
        if os.access(rules, os.X_OK):
            add("ok", "rules-exec", "debian/rules 可执行")
        else:
            add("error", "rules-exec", "debian/rules 没有可执行权限", "chmod +x debian/rules")
        head = rules.read_text(encoding="utf-8", errors="replace").splitlines()[:1]
        if not head or not head[0].startswith("#!") or "make" not in head[0]:
            add("warn", "rules-shebang", "debian/rules 首行不是 `#!/usr/bin/make -f`")

    control = parse_control(deb / "control") if (deb / "control").exists() else None
    changelog = parse_changelog(deb / "changelog") if (deb / "changelog").exists() else None
    meta["control"] = control
    meta["changelog"] = changelog

    if control:
        if not control["source"]:
            add("error", "control-source", "debian/control 缺少 Source 字段")
        if not control["packages"]:
            add("error", "control-package", "debian/control 没有任何 Package 段")
        else:
            add("ok", "control-package", f"二进制包：{', '.join(control['packages'])}")
        if not control["maintainer"]:
            add("error", "control-maintainer", "debian/control 缺少 Maintainer 字段")
        if not control["standards_version"]:
            add("warn", "control-standards", "debian/control 缺少 Standards-Version")

    # debhelper compat
    compat_file = deb / "compat"
    m = re.search(r"debhelper-compat\s*\(\s*=\s*(\d+)\s*\)", control["build_depends"]) if control else None
    if m and compat_file.exists():
        add("error", "dh-compat", "同时存在 debian/compat 与 debhelper-compat 声明（dh 会报错）",
            "删除 debian/compat，只保留 control 中的 debhelper-compat")
    elif m or compat_file.exists():
        level_str = m.group(1) if m else compat_file.read_text().strip()
        try:
            lvl = int(level_str)
            if lvl < int(settings["min_debhelper_compat"]):
                add("warn", "dh-compat", f"debhelper compat={lvl} 过旧", "建议升级到 13")
            else:
                add("ok", "dh-compat", f"debhelper compat={lvl}")
        except ValueError:
            add("warn", "dh-compat", f"无法解析 compat 等级：{level_str}")
    elif control and "debhelper" in control["build_depends"]:
        add("warn", "dh-compat", "使用 debhelper 但未声明 compat 等级", "在 Build-Depends 中加入 debhelper-compat (= 13)")

    # changelog
    if changelog is not None:
        if not changelog.get("valid"):
            add("error", "changelog-format", f"debian/changelog 首行格式不正确：{changelog.get('raw')}",
                "格式：pkg (1.0-ok1) nile; urgency=medium")
        else:
            add("ok", "changelog", f"{changelog['source']} {changelog['version']} → {changelog['distribution']}")
            if control and control["source"] and control["source"] != changelog["source"]:
                add("error", "name-mismatch",
                    f"changelog 源码名 {changelog['source']} 与 control Source {control['source']} 不一致")
            dist = changelog["distribution"]
            if dist == "UNRELEASED":
                add("warn", "changelog-dist", "changelog 发行版为 UNRELEASED（本地可构建，上传 OKBS 前需改成目标系列）")
            elif dist.split("-")[0] not in settings["known_series"]:
                add("info", "changelog-dist",
                    f"发行版 {dist} 不在已知 openKylin 系列 {settings['known_series']} 中，请确认目标分支")
            if not re.search(r"ok\d+", changelog["version"]):
                add("info", "version-suffix", "版本号未带 openKylin 常见的 okN 修订后缀（如 1.0-ok1），按社区要求确认")

    # source format
    fmt = ""
    if (deb / "source/format").exists():
        fmt = (deb / "source/format").read_text().strip()
        add("ok", "source-format", f"源码格式：{fmt}")
    meta["source_format"] = fmt or "1.0"
    if fmt == "3.0 (quilt)" and changelog and changelog.get("valid"):
        ver = changelog["version"]
        if "-" not in ver.split(":")[-1]:
            add("error", "quilt-version", f"3.0 (quilt) 要求带 Debian 修订号的版本（当前 {ver}）",
                "例如 1.2.3-ok1；原生包请改用 3.0 (native)")
        up = upstream_version(ver)
        orig = list(src.parent.glob(f"{changelog['source']}_{up}.orig.tar.*"))
        meta["orig_tarball"] = [str(o) for o in orig]
        if orig:
            add("ok", "orig-tarball", f"找到 orig 包：{orig[0].name}")
        else:
            add("error" if mode in ("source", "full") else "warn", "orig-tarball",
                f"上级目录未找到 {changelog['source']}_{up}.orig.tar.*",
                "构建源码包必须提供；仅 binary 构建可忽略。可用 `git archive`/`origtargz`/上游下载生成")
        series = deb / "patches" / "series"
        if series.exists():
            missing = []
            count = 0
            for line in series.read_text().splitlines():
                p = line.split("#", 1)[0].strip().split(" ")[0]
                if p:
                    count += 1
                    if not (deb / "patches" / p).exists():
                        missing.append(p)
            if missing:
                add("error", "patches", f"series 中列出但不存在的补丁：{missing}")
            else:
                add("ok", "patches", f"补丁 {count} 个，均存在")
    elif fmt == "3.0 (native)" and changelog and changelog.get("valid") and "-" in changelog["version"].split(":")[-1]:
        add("warn", "native-version", "3.0 (native) 格式版本号一般不带 Debian 修订号（-xxx）")

    # 工具链
    for tool, level, hint in (("dpkg-buildpackage", "error", "sudo apt install dpkg-dev"),
                              ("dpkg-checkbuilddeps", "error", "sudo apt install dpkg-dev"),
                              ("fakeroot", "warn", "sudo apt install fakeroot（非 root 构建需要）"),
                              ("lintian", "info", "可选：sudo apt install lintian 做规范检查")):
        if shutil.which(tool):
            add("ok", f"tool-{tool}", f"{tool} 已安装")
        else:
            add(level, f"tool-{tool}", f"未找到 {tool}", hint)
    if control and "debhelper" in control["build_depends"] and not shutil.which("dh"):
        add("error", "tool-dh", "control 依赖 debhelper 但未安装 dh", "sudo apt install debhelper")

    # 构建依赖
    if shutil.which("dpkg-checkbuilddeps"):
        flag = {"any": ["-B"], "all": ["-A"]}.get(mode, [])
        rc, out = run(["dpkg-checkbuilddeps"] + flag, cwd=src, env=c_env())
        if rc == 0:
            add("ok", "build-deps", "构建依赖已全部满足")
        else:
            mm = re.search(r"Unmet build dependencies: (.*)", out, re.I)
            deps = mm.group(1).strip() if mm else out.strip()[-300:]
            meta["unmet_build_deps"] = deps
            add("error", "build-deps", f"缺少构建依赖：{deps}",
                "在源码目录执行 `sudo apt build-dep ./`，或调用 linux-apt 技能安装上述包")

    if (src / ".git").exists() and shutil.which("git"):
        rc, out = run(["git", "status", "--porcelain"], cwd=src)
        if rc == 0 and out.strip():
            add("info", "git-dirty", f"Git 工作区有 {len(out.strip().splitlines())} 处未提交改动")
    return items, meta


def summarize_checks(items):
    errors = [i for i in items if i["level"] == "error"]
    warns = [i for i in items if i["level"] == "warn"]
    return errors, warns


def print_checks(items):
    icon = {"ok": "✅", "warn": "⚠️ ", "error": "❌", "info": "ℹ️ "}
    for i in items:
        line = f"{icon.get(i['level'], '-')} {i['msg']}"
        if i["hint"] and i["level"] in ("error", "warn", "info"):
            line += f"\n     ↳ 建议：{i['hint']}"
        print(line)
    errors, warns = summarize_checks(items)
    print(f"\n预检结果：{len(errors)} 个错误，{len(warns)} 个警告")


# ----------------------------------------------------------------- analyze
def analyze_log_text(text, tail_lines=40):
    lines = text.splitlines()
    causes = []
    seen = set()
    for pat, cat, hint in FAILURE_PATTERNS:
        for idx, line in enumerate(lines):
            if re.search(pat, line):
                if cat not in seen:
                    seen.add(cat)
                    causes.append({"category": cat, "line_no": idx + 1, "line": line.strip()[:300],
                                   "hint": hint})
                break
    err_re = re.compile(r"(^|\s)(error|Error|ERROR)[: ]|\*\*\*|fatal", re.UNICODE)
    noise = re.compile(r"-Werror|error\.(c|h|o|cpp)|liberror|strerror|_error\b")
    excerpts = [f"{i + 1}: {l.strip()[:300]}" for i, l in enumerate(lines)
                if err_re.search(l) and not noise.search(l)]
    # 优先把“第一个错误”放进摘录
    causes.sort(key=lambda c: c["line_no"])
    return {"causes": causes, "error_excerpt": excerpts[:15], "tail": lines[-tail_lines:]}


def cmd_analyze(args, settings):
    p = Path(args.logfile)
    if not p.exists():
        print(f"日志不存在：{p}", file=sys.stderr)
        return 3
    res = analyze_log_text(p.read_text(encoding="utf-8", errors="replace"), settings["tail_lines"])
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        print_analysis(res)
    return 0


def print_analysis(res):
    if res["causes"]:
        print("可能的失败原因（按日志出现先后）：")
        for c in res["causes"]:
            print(f"  ❌ [{c['category']}] 第 {c['line_no']} 行：{c['line']}\n     ↳ 建议：{c['hint']}")
    else:
        print("未匹配到已知失败模式，请查看下方错误摘录与日志尾部。")
    if res["error_excerpt"]:
        print("\n错误摘录：")
        for e in res["error_excerpt"]:
            print("  " + e)


# ----------------------------------------------------------------- build
def find_artifacts(parent, since):
    pats = ("*.deb", "*.udeb", "*.ddeb", "*.changes", "*.buildinfo", "*.dsc",
            "*.debian.tar.*", "*.tar.xz", "*.tar.gz")
    found = set()
    for pat in pats:
        for f in parent.glob(pat):
            try:
                if f.stat().st_mtime >= since - 1:
                    found.add(f)
            except OSError:
                pass
    return sorted(str(f) for f in found)


def write_report(report, log_dir, stem):
    md = [f"# dpkg 构建报告：{report.get('package', '?')} {report.get('version', '')}", "",
          f"- 源码目录：`{report['srcdir']}`",
          f"- 模式：{report['mode']}{'（dry-run 预演）' if report.get('dry_run') else ''}",
          f"- 命令：`{report['command']}`",
          f"- 结果：{'✅ 成功' if report['success'] else '❌ 失败'}（退出码 {report['exit_code']}）",
          f"- 耗时：{report.get('duration_sec', 0)} 秒",
          f"- 日志：`{report.get('log_file', '-')}`", ""]
    if report.get("artifacts"):
        md += ["## 产物", ""] + [f"- `{a}`" for a in report["artifacts"]] + [""]
    if report.get("precheck_errors"):
        md += ["## 预检错误", ""] + [f"- {e}" for e in report["precheck_errors"]] + [""]
    an = report.get("analysis") or {}
    if an.get("causes"):
        md += ["## 失败原因与建议", "", "| 分类 | 日志位置 | 建议 |", "|---|---|---|"]
        md += [f"| {c['category']} | 第 {c['line_no']} 行 | {c['hint']} |" for c in an["causes"]] + [""]
    if an.get("error_excerpt"):
        md += ["## 错误摘录", "", "```"] + an["error_excerpt"] + ["```", ""]
    if report.get("lintian"):
        md += ["## lintian", "", "```", report["lintian"][-3000:], "```", ""]
    md_path = log_dir / f"{stem}.report.md"
    md_path.write_text("\n".join(md), encoding="utf-8")
    json_path = log_dir / f"{stem}.report.json"
    json_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    return str(md_path), str(json_path)


def cmd_build(args, settings):
    src = Path(args.srcdir).resolve()
    mode = args.mode or settings["default_mode"]
    if mode not in MODE_FLAGS:
        print(f"未知模式：{mode}", file=sys.stderr)
        return 3
    items, meta = check_source(src, settings, mode)
    errors, warns = summarize_checks(items)
    if not args.json:
        print("== 预检 ==")
        print_checks(items)

    jobs = args.jobs if args.jobs is not None else int(settings["jobs"])
    if jobs <= 0:
        jobs = os.cpu_count() or 1
    cmd = ["dpkg-buildpackage", "-us", "-uc"] + MODE_FLAGS[mode] + [f"-j{jobs}"]
    if args.skip_deps:
        cmd.append("-d")
    extra_env = {}
    if args.nocheck:
        extra_env["DEB_BUILD_OPTIONS"] = (os.environ.get("DEB_BUILD_OPTIONS", "") + " nocheck").strip()

    changelog = meta.get("changelog") or {}
    pkg = changelog.get("source") or src.name
    ver = changelog.get("version", "")
    log_dir = Path(os.path.expanduser(args.log_dir or settings["log_dir"]))
    log_dir.mkdir(parents=True, exist_ok=True)
    ts = _dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    stem = f"{pkg}_{ver.replace(':', '_')}_{mode}_{ts}"
    report = {"package": pkg, "version": ver, "srcdir": str(src), "mode": mode,
              "dry_run": bool(args.dry_run),
              "command": " ".join(([f"DEB_BUILD_OPTIONS='{extra_env['DEB_BUILD_OPTIONS']}'"] if extra_env else []) + cmd),
              "precheck_errors": [e["msg"] for e in errors],
              "precheck_warnings": [w["msg"] for w in warns]}

    blocking = [e for e in errors if not (args.skip_deps and e["id"] == "build-deps")]
    if blocking and not args.force:
        report.update(success=False, exit_code=2, duration_sec=0)
        md, js = write_report(report, log_dir, stem)
        report["report_md"] = md
        if args.json:
            print(json.dumps(report, ensure_ascii=False, indent=2))
        else:
            print(f"\n⛔ 预检有 {len(blocking)} 个错误，已停止构建（修复后重试，或加 --force 强行构建）。报告：{md}")
        return 2

    log_file = log_dir / f"{stem}.log"
    report["log_file"] = str(log_file)
    start = time.time()

    if args.dry_run:
        # 预演：不编译、不产生产物，只展示将执行的命令和 debian/rules 的执行计划
        out_lines = [f"[dry-run] 将在 {src} 执行：{report['command']}"]
        if shutil.which("make"):
            rc, out = run(["make", "-n", "-f", "debian/rules", "build"], cwd=src, timeout=120, env=c_env(extra_env))
            out_lines += ["[dry-run] make -n -f debian/rules build 输出：", out.strip()]
            ok = rc == 0
        else:
            ok = True
        log_file.write_text("\n".join(out_lines) + "\n", encoding="utf-8")
        report.update(success=ok, exit_code=0 if ok else 1, duration_sec=round(time.time() - start, 1),
                      artifacts=[], analysis=None if ok else analyze_log_text("\n".join(out_lines)))
        md, js = write_report(report, log_dir, stem)
        report["report_md"] = md
        if args.json:
            print(json.dumps(report, ensure_ascii=False, indent=2))
        else:
            print("\n== 预演（dry-run）==")
            print("\n".join(out_lines))
            print(f"\n{'✅ 预演通过' if ok else '❌ 预演失败'}，可去掉 --dry-run 正式构建。报告：{md}")
        return 0 if ok else 1

    if not args.json:
        print(f"\n== 开始构建 ==\n$ {report['command']}\n（完整日志：{log_file}）")
    timeout = args.timeout or int(settings["build_timeout_sec"])
    rc = None
    with open(log_file, "w", encoding="utf-8") as lf:
        lf.write(f"# {report['command']}\n# cwd={src}\n# start={_dt.datetime.now().isoformat()}\n")
        try:
            proc = subprocess.Popen(cmd, cwd=src, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                    text=True, env=c_env(extra_env), errors="replace")
        except FileNotFoundError:
            print("未找到 dpkg-buildpackage，请先安装 dpkg-dev", file=sys.stderr)
            return 3
        try:
            for line in proc.stdout:
                lf.write(line)
                if args.verbose and not args.json:
                    sys.stdout.write(line)
                if time.time() - start > timeout:
                    proc.kill()
                    lf.write(f"\n# TIMEOUT after {timeout}s\n")
                    break
            rc = proc.wait()
        except KeyboardInterrupt:
            proc.kill()
            rc = 130
            lf.write("\n# INTERRUPTED\n")
    duration = round(time.time() - start, 1)
    text = log_file.read_text(encoding="utf-8", errors="replace")
    success = rc == 0
    artifacts = find_artifacts(src.parent, start) if success else []
    report.update(success=success, exit_code=rc, duration_sec=duration, artifacts=artifacts)
    report["analysis"] = None if success else analyze_log_text(text, int(settings["tail_lines"]))

    run_lintian = args.lintian or settings.get("run_lintian")
    if success and run_lintian and shutil.which("lintian"):
        changes = [a for a in artifacts if a.endswith(".changes")]
        target = changes[:1] or [a for a in artifacts if a.endswith(".deb")]
        if target:
            _, lout = run(["lintian", "--info"] + target, timeout=600, env=c_env())
            report["lintian"] = lout
            report["lintian_counts"] = {k: len(re.findall(rf"^{k[0].upper()}: ", lout, re.M))
                                        for k in ("error", "warning")}
    md, js = write_report(report, log_dir, stem)
    report["report_md"] = md
    report["report_json"] = js

    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 0 if success else 1
    print(f"\n== 构建{'成功 ✅' if success else '失败 ❌'}（退出码 {rc}，耗时 {duration}s）==")
    if success:
        print("产物：")
        for a in artifacts:
            print(f"  - {a}")
        if report.get("lintian_counts"):
            print(f"lintian：E={report['lintian_counts']['error']} W={report['lintian_counts']['warning']}")
    else:
        print_analysis(report["analysis"])
        print("\n日志尾部：")
        for l in report["analysis"]["tail"][-15:]:
            print("  | " + l)
    print(f"\n报告：{md}\n日志：{log_file}")
    return 0 if success else 1


# ----------------------------------------------------------------- scaffold
def cmd_scaffold(args, settings):
    src = Path(args.srcdir).resolve()
    deb = src / "debian"
    if deb.exists():
        print(f"⛔ {deb} 已存在，为避免覆盖已停止。", file=sys.stderr)
        return 3
    if not re.fullmatch(r"[a-z0-9][a-z0-9.+-]+", args.name):
        print("包名只能包含小写字母、数字和 . + -，且至少 2 个字符", file=sys.stderr)
        return 3
    maint = args.maintainer
    if not maint:
        n, e = os.environ.get("DEBFULLNAME"), os.environ.get("DEBEMAIL")
        if not (n and e) and shutil.which("git"):
            n = n or run(["git", "config", "user.name"])[1].strip()
            e = e or run(["git", "config", "user.email"])[1].strip()
        maint = f"{n} <{e}>" if n and e and "@" in e else "openKylin Developer <dev@example.com>"
    fmt = "3.0 (native)" if args.native else "3.0 (quilt)"
    version = args.version if (args.native or "-" in args.version) else f"{args.version}-ok1"
    date = _dt.datetime.now(_dt.timezone.utc).strftime("%a, %d %b %Y %H:%M:%S +0000")
    (deb / "source").mkdir(parents=True)
    (deb / "source" / "format").write_text(fmt + "\n")
    (deb / "changelog").write_text(
        f"{args.name} ({version}) {args.series}; urgency=medium\n\n  * Initial release.\n\n -- {maint}  {date}\n")
    (deb / "control").write_text(
        f"Source: {args.name}\nSection: {args.section}\nPriority: optional\nMaintainer: {maint}\n"
        f"Build-Depends: debhelper-compat (= 13)\nStandards-Version: 4.6.2\nRules-Requires-Root: no\n\n"
        f"Package: {args.name}\nArchitecture: {args.arch}\nDepends: ${{misc:Depends}}, ${{shlibs:Depends}}\n"
        f"Description: {args.summary}\n {args.summary}.\n")
    rules = deb / "rules"
    rules.write_text("#!/usr/bin/make -f\n# 由 devops-dpkg-build scaffold 生成\n"
                     "export DH_VERBOSE = 1\n\n%:\n\tdh $@\n")
    rules.chmod(0o755)
    (deb / "copyright").write_text(
        "Format: https://www.debian.org/doc/packaging-manuals/copyright-format/1.0/\n"
        f"Upstream-Name: {args.name}\n\nFiles: *\nCopyright: {_dt.date.today().year} {maint}\n"
        f"License: {args.license}\n Please replace with the full license text or a reference to "
        "/usr/share/common-licenses/.\n")
    print(f"✅ 已生成 {deb}（{fmt}，版本 {version}，系列 {args.series}）")
    print("下一步：补充 Build-Depends / *.install 后执行 `main.py check` 与 `main.py build --dry-run`")
    if fmt == "3.0 (quilt)":
        print(f"提示：quilt 格式构建源码包需要 ../{args.name}_{upstream_version(version)}.orig.tar.xz")
    return 0


def cmd_check(args, settings):
    items, meta = check_source(args.srcdir, settings, args.mode or settings["default_mode"])
    errors, _ = summarize_checks(items)
    if args.json:
        print(json.dumps({"items": items, "meta": meta, "ok": not errors}, ensure_ascii=False, indent=2))
    else:
        print_checks(items)
    return 2 if errors else 0


def main():
    settings = load_settings()
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--json", action="store_true", default=argparse.SUPPRESS,
                        help="以 JSON 输出（便于 Agent 解析）")
    ap = argparse.ArgumentParser(description="openKylin dpkg-buildpackage 编译打包自动化", parents=[common])
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("check", parents=[common], help="预检 debian/ 打包目录")
    p.add_argument("srcdir", nargs="?", default=".")
    p.add_argument("--mode", choices=list(MODE_FLAGS))
    p.set_defaults(func=cmd_check)

    p = sub.add_parser("build", parents=[common], help="执行 dpkg-buildpackage 并总结")
    p.add_argument("srcdir", nargs="?", default=".")
    p.add_argument("--mode", choices=list(MODE_FLAGS), help="binary(默认)/any/all/source/full")
    p.add_argument("--dry-run", action="store_true", help="只预检和预演，不真正编译")
    p.add_argument("--jobs", "-j", type=int, help="并行数，0=CPU 核数")
    p.add_argument("--nocheck", action="store_true", help="跳过测试（DEB_BUILD_OPTIONS=nocheck）")
    p.add_argument("--skip-deps", action="store_true", help="传 -d 跳过构建依赖检查（不推荐）")
    p.add_argument("--force", action="store_true", help="预检有错误也继续构建")
    p.add_argument("--lintian", action="store_true", help="构建成功后运行 lintian")
    p.add_argument("--timeout", type=int, help="构建超时秒数")
    p.add_argument("--log-dir", help="日志与报告目录")
    p.add_argument("--verbose", "-v", action="store_true", help="实时打印构建输出")
    p.set_defaults(func=cmd_build)

    p = sub.add_parser("analyze", parents=[common], help="分析已有构建日志")
    p.add_argument("logfile")
    p.set_defaults(func=cmd_analyze)

    p = sub.add_parser("scaffold", parents=[common], help="为无 debian/ 的项目生成最小打包模板")
    p.add_argument("srcdir", nargs="?", default=".")
    p.add_argument("--name", required=True)
    p.add_argument("--version", required=True)
    p.add_argument("--series", default="nile", help="openKylin 系列（changelog 发行版字段）")
    p.add_argument("--maintainer", help='"姓名 <邮箱>"，默认读 DEBFULLNAME/DEBEMAIL 或 git config')
    p.add_argument("--native", action="store_true", help="使用 3.0 (native) 格式")
    p.add_argument("--arch", default="any")
    p.add_argument("--section", default="utils")
    p.add_argument("--summary", default="openKylin package")
    p.add_argument("--license", default="MulanPSL-2.0")
    p.set_defaults(func=cmd_scaffold)

    args = ap.parse_args()
    if not hasattr(args, "json"):
        args.json = False
    try:
        return args.func(args, settings)
    except KeyboardInterrupt:
        return 130


if __name__ == "__main__":
    sys.exit(main())
