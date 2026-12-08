import io, sys
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
edits = [
 ('docs/PENTAX-K3II-当前入口-2026-12-05.md',
  '测试：**165 项全绿**（2026-12-06 03:30：新增 host 显示探针 8 项 + DPU ID 寄存器假设 1 项）',
  '测试：**170 项全绿**（2026-12-08 20:10：新增显示上电回归 5 项；含 2026-12-06 的 host 显示探针 8 项与 DPU ID 假设 1 项）'),
 ('docs/PENTAX-K3II-方向评估-v9.0-2026-12-06.md', '165 项测试', '170 项测试'),
 ('docs/PENTAX-K3II-缺失项总表-2026-12-05.md', '冻结基线 + 165 项测试', '冻结基线 + 170 项测试'),
]
for p, old, new in edits:
    raw = io.open(p, encoding='utf-8').read()
    c = raw.count(old)
    if c != 1:
        print('[SKIP] %s 命中 %d' % (p, c)); continue
    io.open(p, 'w', encoding='utf-8', newline='').write(raw.replace(old, new))
    print('[OK] %s' % p)
