#!/usr/bin/env python3
# SPDX-License-Identifier: MulanPSL-2.0
"""Read-only openKylin diagnostics. No network requests or privileged changes."""
import argparse
from datetime import datetime, timezone
import html
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import tempfile


def command(argv):
    try:
        result = subprocess.run(argv, capture_output=True, text=True, timeout=20,
                                env={**os.environ, "LC_ALL": "C"})
        return result.returncode, result.stdout, result.stderr
    except (OSError, subprocess.TimeoutExpired) as exc:
        return -1, "", type(exc).__name__


def check(key, title, status, evidence, advice):
    return dict(id=key, title=title, status=status, evidence=evidence, advice=advice)


def collect():
    release = {}
    for line in Path('/etc/os-release').read_text().splitlines():
        if '=' in line:
            key, value = line.split('=', 1)
            release[key] = value.strip('"')
    if release.get('ID', '').lower() != 'openkylin':
        raise RuntimeError('This skill requires openKylin; no report was generated.')
    items = []
    disk = shutil.disk_usage('/')
    used = round(100 * disk.used / disk.total, 1)
    items.append(check('disk', '根分区空间', 'warning' if used >= 85 else 'ok',
                       f'已用 {used}%，可用 {disk.free / 2**30:.1f} GiB',
                       '使用磁盘分析器定位大文件；删除前确认用途。'))
    mem = {}
    for line in Path('/proc/meminfo').read_text().splitlines():
        key, value = line.split(':', 1)
        mem[key] = int(value.strip().split()[0])
    available = round(100 * mem['MemAvailable'] / mem['MemTotal'], 1)
    items.append(check('memory', '可用内存', 'warning' if available < 10 else 'ok',
                       f'可用比例 {available}%', '查看资源监视器，确认高内存进程后再处理。'))
    rc, out, err = command(['systemctl', '--failed', '--no-legend', '--plain', '--no-pager'])
    failed = [line for line in out.splitlines() if line.strip()]
    items.append(check('services', '失败的系统服务',
                       'unknown' if rc else ('warning' if failed else 'ok'),
                       f'{len(failed)} 个失败单元' if rc == 0 else '无法读取服务状态',
                       '运行 systemctl --failed 查看详情；不要直接重启未知服务。'))
    rc, out, err = command(['apt', 'list', '--upgradable'])
    updates = [line for line in out.splitlines() if '/' in line and '[upgradable from:' in line]
    lists = Path('/var/lib/apt/lists')
    stamps = [p.stat().st_mtime for p in lists.glob('*') if p.is_file() and 'Packages' in p.name]
    age = round((datetime.now().timestamp() - max(stamps)) / 86400, 1) if stamps else None
    fresh = age is not None and age <= 7
    items.append(check('updates', '软件更新缓存',
                       'unknown' if rc or not fresh else ('warning' if updates else 'ok'),
                       f'缓存可升级项 {len(updates)}；缓存年龄 {age if age is not None else "未知"} 天',
                       '此检查不联网刷新软件源。缓存过旧时先在软件更新工具中刷新，再重新巡检。'))
    rc, out, err = command(['journalctl', '-b', '-p', 'err', '-n', '200', '--no-pager', '-o', 'json'])
    entries = [line for line in out.splitlines() if line.startswith('{')]
    limited = 'not seeing messages' in err.lower() or 'permission' in err.lower()
    items.append(check('journal', '本次启动错误日志',
                       'unknown' if rc or limited else ('warning' if entries else 'ok'),
                       f'可见错误条目 {len(entries)}（最多读取 200 条）；' + ('读取权限受限' if limited else '未发现权限限制提示'),
                       '本报告不导出日志正文。使用 journalctl -b -p err 在本机查看原因。'))
    for key, executable, title in [('docker', 'docker', '容器部署工具'), ('python', 'python3', 'Python 运行环境')]:
        exists = shutil.which(executable) is not None or Path('/opt/system/bin', executable).is_file()
        items.append(check(key, title, 'ok' if exists else 'unknown',
                           f'{executable} ' + ('可用' if exists else '未在 PATH 中发现'),
                           '工具存在不代表 Astron Agent / Skillhub 已完成部署。'))
    return dict(schema_version=1, generated_at=datetime.now(timezone.utc).isoformat(),
                system=dict(name=release.get('PRETTY_NAME'), version=release.get('VERSION_ID'),
                            architecture=platform.machine(), kernel=platform.release()),
                execution=dict(mode='standalone', native_rpa_verified=False), checks=items)


def render(report):
    labels = {'ok': '正常', 'warning': '需要关注', 'unknown': '尚不能确认'}
    counts = {key: sum(c['status'] == key for c in report['checks']) for key in labels}
    rows = ''.join('<section class="' + c['status'] + '"><h2>' + html.escape(c['title']) +
                   '<span>' + labels[c['status']] + '</span></h2><p>' + html.escape(c['evidence']) +
                   '</p><small>' + html.escape(c['advice']) + '</small></section>' for c in report['checks'])
    return '''<!doctype html><html lang="zh-CN"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>麒麟巡检报告</title>
<style>body{font:16px/1.7 system-ui,sans-serif;background:#f0f4f8;color:#172b4d;margin:0}
main{max-width:980px;margin:40px auto;padding:24px}header{background:#123766;color:white;padding:32px;border-radius:20px}
h1{margin:0;font-size:36px}h2{font-size:18px;margin:0}span{float:right;font-size:14px}section{background:white;padding:24px;margin:16px 0;border-radius:12px;border-left:6px solid #2a9d8f}
.warning{border-color:#e9a23b}.unknown{border-color:#8896ab}small{color:#506078}footer{margin:30px 0}p{margin:12px 0}</style><main><header>
<div>OPENKYLIN · 本机只读诊断</div><h1>麒麟巡检报告</h1><p>''' + html.escape(str(report['system']['name'])) + ' / ' + html.escape(report['system']['architecture']) + \
        '</p><div>' + '　'.join(f'{labels[k]} {v}' for k, v in counts.items()) + \
        '</div></header>' + rows + '<footer>生成时间：' + html.escape(report['generated_at']) + \
        '<br>执行方式：' + html.escape(report['execution']['mode']) + '；原生 RPA 引擎执行：' + ('是' if report['execution']['native_rpa_verified'] else '否') + \
        '。未知项不视为正常。报告不包含主机名、IP、用户名或日志正文。</footer></main></html>'


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    report = collect()
    args.output.mkdir(parents=True, exist_ok=True)
    target = Path(tempfile.mkdtemp(prefix='health-', dir=args.output))
    (target / 'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    (target / 'report.html').write_text(render(report), encoding='utf-8')
    print(json.dumps({'report_directory': str(target), 'checks': len(report['checks'])}))


if __name__ == '__main__':
    main()
