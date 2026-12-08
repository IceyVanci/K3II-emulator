# -*- coding: utf-8 -*-
"""收尾：把 v13.0 第 8 节四行按实测值填死（行前缀替换；读-校验-写分三步）。"""
import io, os, sys
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = os.path.join(ROOT, 'docs', 'PENTAX-K3II-收口-v13.0-2026-12-09.md')
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '_wrap_rows.txt')
text = io.open(P, encoding='utf-8').read()
if len(text) < 5000:
    raise SystemExit('refuse: only %d bytes' % len(text))
new_rows = [ln for ln in io.open(R, encoding='utf-8').read().split('\n') if ln.strip()]
if len(new_rows) != 4:
    raise SystemExit('rows file must have 4 lines, got %d' % len(new_rows))
by_prefix = {r.split(' | ')[0]: r for r in new_rows}
out, hit = [], set()
for ln in text.split('\n'):
    key = ln.split(' | ')[0]
    if key in by_prefix:
        out.append(by_prefix[key]); hit.add(key)
    else:
        out.append(ln)
missing = set(by_prefix) - hit
if missing:
    raise SystemExit('missing rows: %s' % sorted(missing))
io.open(P, 'w', encoding='utf-8', newline='\n').write('\n'.join(out))
print('replaced %d rows' % len(hit))