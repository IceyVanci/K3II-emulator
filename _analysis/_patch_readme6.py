import io, sys
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
p = 'README.md'
txt = io.open(p, encoding='utf-8').read()
edits = []
edits.append(('> 2. **一条命令看效果**：`python run_demo.py`（基线启动 + 按键探针 + 能力对照；`--fast` 只跑启动）。',
              '> 2. **一条命令看效果**：`python run_demo.py`（基线启动 + 按键探针 + 能力对照；`--fast` 只跑启动，\n'>    `--screen` 走旁路出帧，`--bringup` 走「固件自己的 API 上电 -> 上传 -> 出帧」（需检查点）。'))
edits.append(('# 165 项', '# 170 项'))
n = 0
for old, new in edits:
    c = txt.count(old)
    n += c
    txt = txt.replace(old, new)
    print('替换 %r -> %d 处' % (old[:24], c))
anchor = '>   * **已修好的硬件缺口（2026-12-06）**'
assert anchor in txt, '锚点缺失'
add = ('>   * **2026-12-06 收尾：显示全程已做成可复现命令。** `python run_demo.py --bringup` 会从检查点续跑，\n'
       '>     在真实任务上下文里依次调用固件自己的 `init / claim / setmode(flag=1) / setlayers / drv_upload`，\n'
       '>     实测五步返回 0，提交寄存器写 1 次、DPU 捕获 1 帧（上传写 7,200 条），导出 `_analysis/frame_bringup.png`。\n'
       '>     代码 `k3ii/host/display_bringup.py`，回归 `tests/test_display_bringup.py`（5 项，缺检查点时跳过）。\n')
txt = txt.replace(anchor, add + anchor, 1)
io.open(p, 'w', encoding='utf-8', newline='').write(txt)
print('README 已更新')
