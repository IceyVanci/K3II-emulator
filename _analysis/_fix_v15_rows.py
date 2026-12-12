# -*- coding: utf-8 -*-
import io
p = 'docs/PENTAX-K3II-收口-v15.0-2026-12-13.md'
txt = io.open(p, encoding='utf-8').read()
assert len(txt) > 5000
p0 = io.open('_analysis/_p0_row.txt', encoding='utf-8').read().strip()
p7 = io.open('_analysis/_p7_row.txt', encoding='utf-8').read().strip()
chg = io.open('_analysis/_v15_final_row.txt', encoding='utf-8').read().strip()
out = []
n0 = n7 = 0
for ln in txt.splitlines():
    if ln.startswith('| **P0** |'):
        out.append(p0); n0 += 1
    elif ln.startswith('| **P7** |'):
        out.append(p7); n7 += 1
    else:
        out.append(ln)
assert n0 == 1 and n7 == 1, (n0, n7)
new = '\n'.join(out).rstrip('\n') + '\n' + chg + '\n'
io.open(p, 'w', encoding='utf-8', newline='\n').write(new)
print('ok', len(new))