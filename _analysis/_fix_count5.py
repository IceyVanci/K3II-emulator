import io, sys
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
edits = [
 ('README.md', '# 206 项', '# 208 项'),
 ('docs/PENTAX-K3II-当前入口-2026-12-05.md',
  '测试：**206 项全绿**（2026-12-09 01:10：新增 UI 输入 11 项 + 屏幕源 7 项；此前含 UI 布局 9 项、会话 9 项、显示上电回归 5 项等）',
  '测试：**208 项全绿**（2026-12-09 01:30：新增画布抽样/命中测试 2 项；此前含 UI 输入 11 项、屏幕源 7 项、布局 9 项、会话 9 项、显示上电回归 5 项等）'),
 ('docs/PENTAX-K3II-缺失项总表-2026-12-05.md', '冻结基线 + 206 项测试', '冻结基线 + 208 项测试'),
 ('docs/PENTAX-K3II-分析与总结-v10.0-2026-12-08.md', '**206 项全过**', '**208 项全过**'),
 ('docs/PENTAX-K3II-分析与总结-v10.0-2026-12-08.md', '保持 206 项全过', '保持 208 项全过'),
 ('docs/PENTAX-K3II-分析与总结-v10.0-2026-12-08.md', '`tests/` 38 个文件 206 项', '`tests/` 38 个文件 208 项'),
 ('docs/PENTAX-K3II-技术报告-2026-12-08.md', '# 4) 206 项', '# 4) 208 项'),
 ('docs/PENTAX-K3II-与GFX对比及虚拟界面工作量-2026-12-08.md', '47 个 .py（4,827 行）', '48 个 .py（5,037 行）'),
 ('docs/PENTAX-K3II-与GFX对比及虚拟界面工作量-2026-12-08.md', '38 个 .py（2,234 行 / 206 项）', '38 个 .py（2,250 行 / 208 项）'),
 ('docs/PENTAX-K3II-三阶段实施计划-v11.0-2026-12-09.md', '与 206 项测试', '与 208 项测试'),
]
for p, old, new in edits:
    raw = io.open(p, encoding='utf-8').read()
    c = raw.count(old)
    if c != 1:
        print('[SKIP] %s <- %r (命中 %d)' % (p, old[:26], c)); continue
    io.open(p, 'w', encoding='utf-8', newline='').write(raw.replace(old, new))
    print('[OK] %s' % p)
