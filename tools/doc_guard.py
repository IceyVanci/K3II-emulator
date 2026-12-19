#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""v35.0 Phase D：文档占位符/未完成收据守卫。

默认扫描当前有效文档（README/CHANGELOG/VERSION + docs/PENTAX-K3II-*v35.0-2026-12-20.md）
以及活跃阶段报告 _analysis/m114_phase_a_results.md、m115_phase_d_engineering.md、m117_post_d_hardening_soak.md；
拒绝占位符模板/FINAL_* 收据标记/未完成收据措辞（具体模式见 PATTERNS）。历史报告、reviewer 报告、
_analysis/refs 不在默认范围。默认退出 0 当且仅当无命中；`--json` 输出 schema doc-guard-v1。
"""
import argparse, json, pathlib, re, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
PATTERNS = [
    ('placeholder-token', re.compile(r'__PLACEHOLDER__|__PENDING__|FINAL_[A-Z][A-Z0-9_]*|\{\{[^}]*\}\}')),
    ('pending-receipt', re.compile(r'待填（|待回填|待补录|待复核|待最终\s*gate|评审中|待本轮[^\n]{0,20}(?:填|补)|最终门禁后填入|填入(?:本节|本|到|收据|结果)|(?<!已)补录|回填(?:收据|本节|结果|门禁|待)|(?:收据|结果|本节|门禁).{0,8}回填')),
]
REPORT_FILES = ['_analysis/m114_phase_a_results.md', '_analysis/m115_phase_d_engineering.md', '_analysis/m117_post_d_hardening_soak.md']

def active_files(root=ROOT):
    root = pathlib.Path(root)
    out = [root / 'README.md', root / 'CHANGELOG.md', root / 'VERSION']
    out += sorted((root / 'docs').glob('PENTAX-K3II-*v35.0-2026-12-20.md'))
    out += [root / rel for rel in REPORT_FILES]
    return [p for p in out if p.is_file()]

def scan(files):
    hits = []
    for p in files:
        try:
            text = pathlib.Path(p).read_text(encoding='utf-8', errors='replace')
        except OSError as exc:
            hits.append({'file': str(p), 'line': 0, 'kind': 'unreadable', 'text': str(exc)})
            continue
        for i, line in enumerate(text.splitlines(), 1):
            for kind, pat in PATTERNS:
                m = pat.search(line)
                if m:
                    hits.append({'file': str(p), 'line': i, 'kind': kind, 'token': m.group(0), 'text': line.strip()[:220]})
    return hits

def main(argv=None):
    ap = argparse.ArgumentParser(description='v35 Phase D doc placeholder guard')
    ap.add_argument('--json', action='store_true')
    ap.add_argument('--root', default=str(ROOT))
    ap.add_argument('files', nargs='*', help='显式文件列表（省略=当前有效交付文档）')
    args = ap.parse_args(argv)
    root = pathlib.Path(args.root).resolve()
    files = [pathlib.Path(f).resolve() for f in args.files] if args.files else active_files(root)
    hits = scan(files)
    ok = not hits
    doc = {'schema': 'doc-guard-v1', 'ok': ok, 'scanned': [str(p) for p in files], 'hits': hits}
    if args.json:
        print(json.dumps(doc, ensure_ascii=False, indent=2))
    else:
        print('doc_guard: %s；扫描 %d 文件，命中 %d' % ('PASS' if ok else 'FAIL', len(files), len(hits)))
        for h in hits[:30]:
            print('  [%s] %s:%s  %s' % (h['kind'], h['file'], h['line'], h.get('text', '')))
    return 0 if ok else 1

if __name__ == '__main__':
    raise SystemExit(main())
