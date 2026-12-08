import io, sys
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
p = 'README.md'
ls = io.open(p, encoding='utf-8').read().split(chr(10))
idx = None
for i, ln in enumerate(ls):
    if '与 GFX100S 的对比与' in ln:
        idx = i; break
assert idx is not None, '锚点缺失'
add = ['> 三阶段实施计划（A 虚拟界面 → B 固件自绘 → C 完整机身）：[实施计划 v11.0](docs/PENTAX-K3II-三阶段实施计划-v11.0-2026-12-09.md)。']
ls = ls[:idx+1] + add + ls[idx+1:]
io.open(p, 'w', encoding='utf-8', newline='').write(chr(10).join(ls))
print('README 行数 %d' % len(ls))
