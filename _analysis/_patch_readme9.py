import io, sys
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
p = 'README.md'
ls = io.open(p, encoding='utf-8').read().split(chr(10))
idx = None
for i, ln in enumerate(ls):
    if '交付态与维护判据' in ln:
        idx = i; break
assert idx is not None, '锚点缺失'
add = ['> 与 GFX100S 的对比与「做虚拟界面」工作量估算：[对比与工作量](docs/PENTAX-K3II-与GFX对比及虚拟界面工作量-2026-12-08.md)。']
ls = ls[:idx+1] + add + ls[idx+1:]
io.open(p, 'w', encoding='utf-8', newline='').write(chr(10).join(ls))
print('README 行数 %d' % len(ls))
