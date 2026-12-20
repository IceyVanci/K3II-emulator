#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""v35.0 Phase D：从 gate / clean-clone 原始日志抽取收据数字（防手工填数/占位残留；只读日志，不改文档）。

用法：python tools/collect_receipts.py [--gate LOG] [--clone LOG] [--json|--md]
默认读取 _analysis/m113_gate_v35_c4_final.txt 与 _analysis/m113_clean_clone_v35_c4_final.txt（若存在）；
输出 schema receipts-v1：pytest passed/skipped/warnings/seconds、collect、四项耗时、AV 噪声、clean-clone 各步 exit/耗时/HEAD/zip/tracked/initial。
"""
import argparse, json, pathlib, re, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]

def read_text(path):
    b = pathlib.Path(path).read_bytes()
    if b.startswith(b'\xff\xfe') or b.startswith(b'\xfe\xff'):
        return b.decode('utf-16', errors='replace')
    return b.decode('utf-8-sig', errors='replace')

def parse_text(text):
    out = {}
    # pytest 摘要可能带 failed/error/deselected 前缀；同一日志多摘要取最后一个；失败/错误显式保留，不能当干净通过。
    sums = list(re.finditer(r'((?:(?:\d+ (?:failed|error|errors|deselected),\s*)*))(\d+) passed(?:,\s*(\d+) skipped)?(?:,\s*(\d+) warnings?)?\s+in\s+([0-9.]+)s', text))
    if sums:
        m = sums[-1]; pre = m.group(1) or ''
        failed = sum(int(x) for x in re.findall(r'(\d+) failed', pre))
        errors = sum(int(x) for x in re.findall(r'(\d+) errors?', pre))
        out['pytest'] = {'passed': int(m.group(2)), 'failed': failed, 'errors': errors,
                         'skipped': int(m.group(3) or 0), 'warnings': int(m.group(4) or 0), 'seconds': float(m.group(5))}
    ms = re.findall(r'(\d+)\s+tests collected in\s+([0-9.]+)s', text)
    if ms:
        out['collect'] = {'count': int(ms[-1][0]), 'seconds': float(ms[-1][1])}
    steps = {}
    for name, code, sec in re.findall(r'---\s*([\w-]+)\s*\(exit\s+(\d+),\s*([0-9.]+)s\)\s*---', text):
        steps[name] = {'exit': int(code), 'seconds': float(sec)}
    if steps: out['steps'] = steps
    mt = {}
    for label, pat in (('verify_all', r'verify_all\s+([0-9.]+)s'), ('verify_lv', r'verify_lv\s+([0-9.]+)s'),
                       ('consistency', r'consistency_check\s+([0-9.]+)s'), ('pytest_wall', r'pytest 全量\s+([0-9.]+)s')):
        x = re.findall(pat, text)
        if x: mt[label] = float(x[-1])
    if mt: out['timings'] = mt
    m4 = re.search(r'四项检查：全部通过，总耗时\s+([0-9.]+)\s*秒', text)
    if m4: out['four_items_seconds'] = float(m4.group(1))
    mw = re.search(r'\[wrapper\] sandbox_gate exit=(\d+) elapsed=([0-9.]+)s at ([0-9-]+ [0-9:]+)', text)
    if mw: out['wrapper'] = {'exit': int(mw.group(1)), 'elapsed_s': float(mw.group(2)), 'at': mw.group(3)}
    ma = re.search(r'AV[^\n]*?(\d+)\s*行', text)
    if ma: out['av_lines'] = int(ma.group(1))
    mc = re.search(r'==\s*clean-clone\s+([^@]+)@\s+([0-9-]+ [0-9:]+)\s+HEAD\s+([0-9a-f]+)', text)
    if mc: out['clone'] = {'label': mc.group(1).strip(), 'started': mc.group(2), 'head': mc.group(3)}
    for k, pat in (('zip_bytes', r'zip_bytes=(\d+)'), ('tracked', r'tracked=(\d+)'), ('initial', r'initial=(\d+)')):
        x = re.findall(pat, text)
        if x: out[k] = int(x[-1])
    return out

def parse_file(path):
    p = pathlib.Path(path)
    if not p.exists(): return {'path': str(p), 'missing': True}
    d = parse_text(read_text(p)); d['path'] = str(p); return d

def main(argv=None):
    ap = argparse.ArgumentParser(description='v35 Phase D receipt extractor')
    ap.add_argument('--gate', action='append', default=None)
    ap.add_argument('--clone', action='append', default=None)
    ap.add_argument('--json', action='store_true'); ap.add_argument('--md', action='store_true')
    a = ap.parse_args(argv)
    gates = a.gate or [str(ROOT / '_analysis' / 'm113_gate_v35_c4_final.txt')]
    clones = a.clone or [str(ROOT / '_analysis' / 'm113_clean_clone_v35_c4_final.txt')]
    doc = {'schema': 'receipts-v1', 'gates': [parse_file(g) for g in gates], 'clones': [parse_file(c) for c in clones]}
    missing = [x['path'] for x in doc['gates'] + doc['clones'] if x.get('missing')]
    doc['missing'] = missing
    if a.json:
        print(json.dumps(doc, ensure_ascii=False, indent=2)); return 2 if missing else 0
    if a.md:
        for g in doc['gates']:
            if g.get('missing'): print('- gate missing:', g['path']); continue
            p = g.get('pytest', {}); print('- gate %s：pytest %s passed / %s failed / %s errors / %s skipped / %s warnings / %ss；collect %s；四项 %ss；AV %s；wrapper exit %s/%ss' % (
                pathlib.Path(g['path']).name, p.get('passed'), p.get('failed'), p.get('errors'), p.get('skipped'), p.get('warnings'), p.get('seconds'),
                g.get('collect'), g.get('four_items_seconds'), g.get('av_lines'),
                (g.get('wrapper') or {}).get('exit'), (g.get('wrapper') or {}).get('elapsed_s')))
        for c in doc['clones']:
            if c.get('missing'): print('- clone missing:', c['path']); continue
            print('- clone %s：HEAD %s；zip %s B；tracked %s / initial %s；collect %s；steps %r' % (
                pathlib.Path(c['path']).name, (c.get('clone') or {}).get('head'), c.get('zip_bytes'), c.get('tracked'), c.get('initial'), c.get('collect'), c.get('steps')))
        return 2 if missing else 0
    print(json.dumps(doc, ensure_ascii=False, indent=2)); return 2 if missing else 0

if __name__ == '__main__':
    raise SystemExit(main())
