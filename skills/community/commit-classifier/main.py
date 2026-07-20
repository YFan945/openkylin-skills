#!/usr/bin/env python3
"""Commit 分类与优先级评估工具
支持单条 commit 分析和批量 Excel/CSV 文件分析
"""
import re
import sys
import json
from pathlib import Path

try:
    import openpyxl
except ImportError:
    openpyxl = None

try:
    import pandas as pd
except ImportError:
    pd = None


def classify_type(msg):
    """对 commit message 进行类型分类
    返回: (major, minor)
    - major: feature / bugfix / other
    - minor: 具体细类 (feature/bugfix/merge/sync/packaging/refactor/remove/changelog/
             translation/docs/version_bump/chore/style/rebuild/init/generic_update/other)
    """
    if not msg or not msg.strip():
        return ('other', 'other')
    
    full = msg.strip()
    first_line = full.split('\n')[0].strip()
    low = first_line.lower()
    full_low = full.lower()
    
    # ===== OTHER 特殊类型（优先判断）=====
    
    # Merge
    if low.startswith('merge ') or low.startswith('mrege '):
        return ('other', 'merge')
    
    # Translation
    if 'weblate' in low or 'translated using' in low:
        return ('other', 'translation')
    if re.match(r'^(更新翻译|翻译更新|added translation using weblate)', low):
        return ('other', 'translation')
    
    # Sync
    if re.match(r'^import (upstream|debian)', low):
        return ('other', 'sync')
    if re.match(r'^(sync|merge upstream)', low):
        return ('other', 'sync')
    if re.match(r'^sync\b', low):
        return ('other', 'sync')
    
    # Changelog
    if re.match(r'^(changelog|refresh.*changelog|更新日志|update changelog)', low):
        return ('other', 'changelog')
    if re.match(r'^build:\s*update changelog', low):
        return ('other', 'changelog')
    if re.match(r'^changelog:', low):
        return ('other', 'changelog')
    if re.search(r'update changelog', low) and len(first_line) < 50:
        return ('other', 'changelog')
    
    # Docs
    if re.match(r'^(docs|doc)[\(:]', low):
        return ('other', 'docs')
    if 'upload 开始贡献' in first_line:
        return ('other', 'docs')
    if re.match(r'^(更新?readme|readme)', low, re.IGNORECASE):
        return ('other', 'docs')
    if re.match(r'^docs\b', low):
        return ('other', 'docs')
    
    # Packaging
    if re.match(r'^changed debian/source/format', low):
        return ('other', 'packaging')
    if re.match(r'^(modify|update) debian/control\b', low):
        return ('other', 'packaging')
    if re.match(r'^(debian|packaging):\s*(add watch|add changelog)', low):
        return ('other', 'packaging')
    if re.match(r'^change format to native', low):
        return ('other', 'packaging')
    if re.match(r'^debian/', low):
        return ('other', 'packaging')
    if re.match(r'^packaging[\(:]', low):
        return ('other', 'packaging')
    if 'debuild-depends' in low:
        return ('other', 'packaging')
    if re.match(r'^modify (debian|packaging)', low):
        return ('other', 'packaging')
    if re.match(r'^update (debian|packaging)', low):
        return ('other', 'packaging')
    if re.match(r'^multiarch', low):
        return ('other', 'packaging')
    if re.match(r'^删除openssl.*已存在.*同名包', first_line):
        return ('other', 'packaging')
    
    # Chore
    if re.match(r'^chore[\(:]', low):
        return ('other', 'chore')
    if re.match(r'^\[chore\]', low):
        return ('other', 'chore')
    
    # Style
    if re.match(r'^style[\(:]', low):
        return ('other', 'style')
    if re.match(r'^🌈\s*style', low):
        return ('other', 'style')
    
    # Rebuild
    if re.match(r'^(no-change )?rebuild\b', low):
        return ('other', 'rebuild')
    
    # Init
    if low in ('first commit', 'init commit', 'init', 'initial commit'):
        return ('other', 'init')
    if re.match(r'^init\s+\d', low):
        return ('other', 'init')
    
    # ===== BUGFIX =====
    if re.match(r'^fix[\(:]', low):
        return ('bugfix', 'bugfix')
    if re.match(r'^fixbug', low):
        return ('bugfix', 'bugfix')
    if re.match(r'^[\w/\-\.]+:\s*fix', low):
        return ('bugfix', 'bugfix')
    if re.match(r'^!?\d*\s*fix', low):
        return ('bugfix', 'bugfix')
    if re.search(r'\bfix(ed|es|ing|up)?\b', low):
        return ('bugfix', 'bugfix')
    if re.search(r'bug\s*[#iId]?\s*\d', low):
        return ('bugfix', 'bugfix')
    if re.search(r'bugid\s*[:#]', low):
        return ('bugfix', 'bugfix')
    if re.search(r'issue\s*#?\d', low):
        return ('bugfix', 'bugfix')
    if re.search(r'close\s*[-:]?\s*(cd\s*)?#?\d', low):
        return ('bugfix', 'bugfix')
    if re.search(r'!?\d+\s*close', low):
        return ('bugfix', 'bugfix')
    
    # 中文 bugfix 关键词
    cn_bug = [r'修复', r'修正', r'纠正', r'解决', r'处理.*(?:问题|异常|错误|bug)',
              r'(?:问题|异常|错误|缺陷|故障|崩溃|闪退|卡死|死机|挂起|超时)']
    for pat in cn_bug:
        if re.search(pat, first_line):
            return ('bugfix', 'bugfix')
    
    if re.match(r'^【', first_line):
        return ('bugfix', 'bugfix')
    if re.match(r'^\d{4,}\s+【', first_line):
        return ('bugfix', 'bugfix')
    if re.match(r'^\d{5,}\s', first_line):
        return ('bugfix', 'bugfix')
    
    # 英文 bugfix 关键词
    eng_bug = ['bugfix', 'bug fix', 'hotfix', 'workaround', 'regression',
               'crash', 'panic', 'null pointer', 'memory leak', 'race condition',
               'deadlock', 'use-after-free', 'buffer overflow', 'segfault', 'sigsegv']
    for kw in eng_bug:
        if kw in low:
            return ('bugfix', 'bugfix')
    
    if re.search(r'cve-|security|漏洞', low):
        return ('bugfix', 'bugfix')
    
    # "修改" + 负面词汇 → bugfix
    if re.match(r'^修改', first_line):
        if re.search(r'(不|无法|没有|异常|错误|失败|问题|丢失|缺失|重复|多余|错位|乱|漏|显示不|遮挡|溢出|不对)', first_line):
            return ('bugfix', 'bugfix')
        if re.search(r'(显示|渲染|绘制|对齐|位置|大小|颜色|字体|间距|顺序|状态|逻辑)', first_line):
            return ('bugfix', 'bugfix')
    
    if re.search(r'(兼容|适配|compati)', low):
        return ('bugfix', 'bugfix')
    if re.search(r"\b(don't|do not|avoid|prevent|suppress|fallback|work around)\b", low):
        return ('bugfix', 'bugfix')
    if re.match(r'^#?\d{4,}\b', first_line):
        return ('bugfix', 'bugfix')
    
    # ===== FEATURE =====
    if re.match(r'^feat[\(:]', low):
        return ('feature', 'feature')
    if re.match(r'^(新增|添加|增加|引入|开发|上线|提供|创建)', first_line):
        return ('feature', 'feature')
    
    # 带 scope 的 feature
    scoped_m = re.match(r'^([\w/\-\.]+):\s+(.+)', first_line)
    if scoped_m:
        scope = scoped_m.group(1).lower()
        action = scoped_m.group(2).lower()
        non_feat = {'docs','doc','chore','style','packaging','debian','build','test','tests','ci'}
        if scope not in non_feat:
            if re.match(r'(add|added|support|implement|introduce|create|enable|provide)\b', action):
                return ('feature', 'feature')
    
    if re.match(r'^(add|added|support|implement|introduce|create|enable|provide)\b', low):
        return ('feature', 'feature')
    if re.match(r'^支持', first_line):
        return ('feature', 'feature')
    if re.match(r'^(feat|feature)[\(: ]', low):
        return ('feature', 'feature')
    if re.search(r'(新增|添加|加入).*(功能|模块|组件|接口|api|插件|引擎|驱动|服务)', first_line):
        return ('feature', 'feature')
    if re.search(r'(支持|兼容).*(格式|协议|标准|平台|架构)', first_line):
        return ('feature', 'feature')
    
    # ===== 剩余 OTHER 细分 =====
    if re.match(r'^refactor', low):
        return ('other', 'refactor')
    if '重构' in first_line:
        return ('other', 'refactor')
    if re.match(r'^(remove|删除|移除)', low):
        return ('other', 'remove')
    if re.match(r'^(update|更新)\s*(version|版本)', low):
        return ('other', 'version_bump')
    if re.match(r'^update version', low):
        return ('other', 'version_bump')
    if re.match(r'^bump\s', low):
        return ('other', 'version_bump')
    if re.match(r'^修改', first_line):
        if re.search(r'(control|deb|打包|依赖|depend)', first_line):
            return ('other', 'packaging')
        return ('other', 'generic_update')
    if re.match(r'^(优化|改进)', first_line):
        if re.search(r'(逻辑|流程|算法|性能|效率|速度|内存|占用|体验|交互)', first_line):
            return ('feature', 'feature')
        return ('other', 'refactor')
    if re.match(r'^(update|更新)', low):
        if re.search(r'(修复|解决|fix|bug|错误|异常|问题)', low):
            return ('bugfix', 'bugfix')
        if re.search(r'(version|版本|changelog|readme|doc|翻译|translation|control|depends|dependency)', low):
            return ('other', 'version_bump')
        return ('other', 'generic_update')
    if re.match(r'^(更改|调整|切换|设置|配置)', first_line):
        return ('other', 'generic_update')
    if re.match(r'^(完成|实现)', first_line):
        return ('feature', 'feature')
    if re.match(r'^(阶段提交|临时|测试)', first_line):
        return ('other', 'generic_update')
    if re.match(r'^(ensure|确保)', low):
        return ('bugfix', 'bugfix')
    
    return ('other', 'other')


def classify_importance(msg, major, minor, added_lines=0, removed_lines=0):
    """评估 commit 优先级
    返回: '高' / '中' / '低'
    """
    added = int(added_lines) if added_lines else 0
    removed = int(removed_lines) if removed_lines else 0
    total_changes = added + removed
    
    # bugfix 和 feature 默认高
    if major in ('bugfix', 'feature'):
        return '高'
    
    # 安全相关，无论什么类型都升为高
    if msg:
        low = msg.lower()
        if re.search(r'cve-|security|漏洞|提权|逃逸|数据丢失|data loss|死锁|deadlock', low):
            return '高'
    
    # 超大改动也升为高
    if total_changes > 2000:
        return '高'
    
    # 中：sync / packaging / refactor / remove
    if minor in ('sync', 'packaging', 'refactor', 'remove'):
        return '中'
    
    # chore 如果涉及关键配置也可能中等
    if minor == 'chore' and total_changes > 200:
        return '中'
    
    # 其余 → 低
    return '低'


def classify_commit(msg, added_lines=0, removed_lines=0):
    """对单条 commit 进行分类和优先级评估
    返回: {type, subtype, importance, analysis}
    """
    major, minor = classify_type(msg)
    importance = classify_importance(msg, major, minor, added_lines, removed_lines)
    
    # 生成分析说明
    analysis = _generate_analysis(major, minor, importance, msg, added_lines, removed_lines)
    
    return {
        'type': major,
        'subtype': minor,
        'importance': importance,
        'analysis': analysis
    }


def _generate_analysis(major, minor, importance, msg, added, removed):
    """生成分类分析说明"""
    parts = []
    
    # 类型判断依据
    first_line = (msg or '').split('\n')[0].strip() if msg else ''
    if minor == 'merge':
        parts.append('以 Merge 开头，属于合并提交')
    elif minor == 'translation':
        parts.append('涉及翻译/Weblate，属于翻译更新')
    elif minor == 'sync':
        parts.append('涉及上游同步，属于 sync 类型')
    elif minor == 'packaging':
        parts.append('涉及 debian/ 打包相关，属于 packaging 类型')
    elif minor == 'bugfix':
        parts.append('属于缺陷修复')
    elif minor == 'feature':
        parts.append('属于新功能/特性')
    elif minor == 'refactor':
        parts.append('属于代码重构')
    elif minor == 'docs':
        parts.append('属于文档更新')
    elif minor == 'changelog':
        parts.append('属于 changelog 更新')
    elif minor == 'version_bump':
        parts.append('属于版本号更新')
    
    # 优先级判断依据
    if importance == '高':
        if major in ('bugfix', 'feature'):
            parts.append(f'{major} 类型默认高优先级')
        elif re.search(r'cve-|security|漏洞', (msg or '').lower()):
            parts.append('涉及安全相关，提升为高优先级')
        elif int(added or 0) + int(removed or 0) > 2000:
            parts.append('代码变更量超过 2000 行，提升为高优先级')
    elif importance == '中':
        parts.append(f'{minor} 类型属于关键维护工作，评估为中优先级')
    
    return '；'.join(parts) if parts else '按默认规则分类'


def batch_classify_xlsx(input_path, output_path=None):
    """批量分析 Excel 文件中的 commit
    返回统计结果 dict
    """
    if not openpyxl:
        raise ImportError("需要安装 openpyxl: pip install openpyxl")
    
    wb = openpyxl.load_workbook(input_path)
    ws = wb.active
    
    # 识别列
    headers = [str(cell.value or '').strip() for cell in ws[1]]
    
    # 查找 message 列
    msg_col = None
    for i, h in enumerate(headers):
        if any(kw in h for kw in ['补丁说明', '描述', 'message', 'commit', '说明', '描述信息']):
            msg_col = i
            break
    if msg_col is None:
        # 尝试第4列（索引3），常见格式
        msg_col = 3
    
    # 查找行数列
    added_col = None
    removed_col = None
    for i, h in enumerate(headers):
        if '新增' in h or 'added' in h.lower() or 'add' in h.lower():
            added_col = i
        if '删除' in h or 'removed' in h.lower() or 'delete' in h.lower():
            removed_col = i
    
    total = ws.max_row - 1
    from collections import Counter
    type_counter = Counter()
    subtype_counter = Counter()
    imp_counter = Counter()
    
    # 添加分类结果列
    type_col_idx = len(headers) + 1
    imp_col_idx = len(headers) + 2
    ws.cell(row=1, column=type_col_idx, value='类型')
    ws.cell(row=1, column=imp_col_idx, value='重要程度')
    
    for row_idx in range(2, ws.max_row + 1):
        msg = ws.cell(row=row_idx, column=msg_col + 1).value
        added = ws.cell(row=row_idx, column=added_col + 1).value if added_col is not None else 0
        removed = ws.cell(row=row_idx, column=removed_col + 1).value if removed_col is not None else 0
        
        result = classify_commit(msg, added, removed)
        
        ws.cell(row=row_idx, column=type_col_idx, value=result['subtype'])
        ws.cell(row=row_idx, column=imp_col_idx, value=result['importance'])
        
        type_counter[result['type']] += 1
        subtype_counter[result['subtype']] += 1
        imp_counter[result['importance']] += 1
    
    # 保存
    if output_path is None:
        p = Path(input_path)
        output_path = str(p.parent / f"{p.stem}_classified{p.suffix}")
    
    wb.save(output_path)
    
    return {
        'total': total,
        'type_distribution': dict(type_counter.most_common()),
        'subtype_distribution': dict(subtype_counter.most_common()),
        'importance_distribution': {k: imp_counter.get(k, 0) for k in ['高', '中', '低']},
        'output_file': output_path
    }


def main():
    """命令行入口"""
    if len(sys.argv) < 2:
        print("用法:")
        print("  python main.py single '<commit message>' [added_lines] [removed_lines]")
        print("  python main.py batch <input.xlsx> [output.xlsx]")
        print("  python main.py json '<commit message>' [added_lines] [removed_lines]")
        sys.exit(1)
    
    mode = sys.argv[1]
    
    if mode == 'single':
        if len(sys.argv) < 3:
            print("错误：请提供 commit message")
            sys.exit(1)
        msg = sys.argv[2]
        added = int(sys.argv[3]) if len(sys.argv) > 3 else 0
        removed = int(sys.argv[4]) if len(sys.argv) > 4 else 0
        
        result = classify_commit(msg, added, removed)
        print(f"类型：{result['type']}")
        print(f"细类：{result['subtype']}")
        print(f"优先级：{result['importance']}")
        print(f"分析：{result['analysis']}")
    
    elif mode == 'json':
        if len(sys.argv) < 3:
            print("错误：请提供 commit message")
            sys.exit(1)
        msg = sys.argv[2]
        added = int(sys.argv[3]) if len(sys.argv) > 3 else 0
        removed = int(sys.argv[4]) if len(sys.argv) > 4 else 0
        
        result = classify_commit(msg, added, removed)
        print(json.dumps(result, ensure_ascii=False, indent=2))
    
    elif mode == 'batch':
        if len(sys.argv) < 3:
            print("错误：请提供输入文件路径")
            sys.exit(1)
        input_path = sys.argv[2]
        output_path = sys.argv[3] if len(sys.argv) > 3 else None
        
        result = batch_classify_xlsx(input_path, output_path)
        print(f"总计：{result['total']} 条")
        print(f"\n类型分布：")
        for t, c in result['type_distribution'].items():
            print(f"  {t}: {c} ({c*100/result['total']:.1f}%)")
        print(f"\n优先级分布：")
        for i in ['高', '中', '低']:
            c = result['importance_distribution'].get(i, 0)
            print(f"  {i}: {c} ({c*100/result['total']:.1f}%)")
        print(f"\n结果已保存：{result['output_file']}")
    
    else:
        print(f"未知模式：{mode}")
        sys.exit(1)


if __name__ == '__main__':
    main()
