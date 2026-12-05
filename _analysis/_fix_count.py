import io, sys
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
edits = [
 ('docs/PENTAX-K3II-当前入口-2026-12-05.md', '测试：**156 项全绿**（2026-12-05 19:20 新增 1 项「第二核默认 SVC 入口不跑进 DRAM」回归）', '测试：**165 项全绿**（2026-12-06 03:30：新增 host 显示探针 8 项 + DPU ID 寄存器假设 1 项）'),
 ('docs/PENTAX-K3II-缺失项总表-2026-12-05.md', '冻结基线 + 156 项测试 + 一键演示 run_demo.py', '冻结基线 + 165 项测试 + 一键演示 run_demo.py'),
]
for p, old, new in edits:
    raw = io.open(p, encoding='utf-8').read()
    n = raw.count(old)
    if n != 1:
        print('[SKIP] %s 命中 %d 次' % (p, n))
        continue
    io.open(p, 'w', encoding='utf-8', newline='').write(raw.replace(old, new))
    print('[OK] %s' % p)
