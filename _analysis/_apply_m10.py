import io, sys
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, '_analysis')
from doc_append import append_safely
append_safely('docs/PENTAX-K3II-自主推进记录-2026-12-05.md', '_analysis/_snip_m10.md')
p = 'README.md'
ls = io.open(p, encoding='utf-8').read().split(chr(10))
idx = None
for i, ln in enumerate(ls):
    if '过程记录：[自主推进记录]' in ln:
        idx = i; break
assert idx is not None, '锚点缺失'
add = [
 '> 交付态与维护判据：[分析与总结 v10.0](docs/PENTAX-K3II-分析与总结-v10.0-2026-12-08.md)',
 '> （含验收证据、剩余问题的性质、四条维护判据与交付清单）。',
]
ls = ls[:idx+1] + add + ls[idx+1:]
io.open(p, 'w', encoding='utf-8', newline='').write(chr(10).join(ls))
print('README 行数 %d' % len(ls))
