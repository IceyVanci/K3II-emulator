import io, sys
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
edits = [
 ('README.md', '# 170 项', '# 188 项'),
 ('docs/PENTAX-K3II-当前入口-2026-12-05.md',
  '测试：**170 项全绿**（2026-12-08 20:10：新增显示上电回归 5 项；含 2026-12-06 的 host 显示探针 8 项与 DPU ID 假设 1 项）',
  '测试：**188 项全绿**（2026-12-09 00:40：新增 UI 布局 9 项 + 会话 9 项；此前含显示上电回归 5 项、host 显示探针 8 项、DPU ID 假设 1 项）'),
 ('docs/PENTAX-K3II-缺失项总表-2026-12-05.md', '冻结基线 + 170 项测试', '冻结基线 + 188 项测试'),
 ('docs/PENTAX-K3II-分析与总结-v10.0-2026-12-08.md', '**170 项全过**', '**188 项全过**'),
 ('docs/PENTAX-K3II-分析与总结-v10.0-2026-12-08.md', '保持 170 项全过', '保持 188 项全过'),
 ('docs/PENTAX-K3II-分析与总结-v10.0-2026-12-08.md', '`tests/` 33 个文件 170 项', '`tests/` 36 个文件 188 项'),
 ('docs/PENTAX-K3II-技术报告-2026-12-08.md', '# 4) 170 项', '# 4) 188 项'),
 ('docs/PENTAX-K3II-与GFX对比及虚拟界面工作量-2026-12-08.md', '34 个 .py（1,858 行 / 170 项）', '36 个 .py（2,021 行 / 188 项）'),
 ('docs/PENTAX-K3II-与GFX对比及虚拟界面工作量-2026-12-08.md', '42 个 .py（4,353 行）', '45 个 .py（4,618 行）'),
 ('docs/PENTAX-K3II-三阶段实施计划-v11.0-2026-12-09.md', '与 170 项测试', '与 188 项测试'),
]
for p, old, new in edits:
    raw = io.open(p, encoding='utf-8').read()
    c = raw.count(old)
    if c != 1:
        print('[SKIP] %s <- %r (命中 %d)' % (p, old[:30], c)); continue
    io.open(p, 'w', encoding='utf-8', newline='').write(raw.replace(old, new))
    print('[OK] %s' % p)
