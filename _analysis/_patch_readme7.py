import io, sys
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
p = 'README.md'
ls = io.open(p, encoding='utf-8').read().split(chr(10))
hit = 0
for i, ln in enumerate(ls):
    if '一条命令看效果' in ln:
        ls[i] = "> 2. **一条命令看效果**：`python run_demo.py`（基线启动 + 按键探针 + 能力对照；`--fast` 只跑启动，`--screen` 走旁路出帧，`--bringup` 走「固件自己的 API 上电 -> 上传 -> 出帧」，需检查点）。"
        hit += 1
    elif ln.strip() == '>    & $PY -m pytest tests -q                     # 165 项':
        ls[i] = ln.replace('165 项', '170 项')
        hit += 1
assert hit == 2, hit
idx = None
for i, ln in enumerate(ls):
    if '已修好的硬件缺口' in ln:
        idx = i
        break
assert idx is not None
new = [
    ">   * **2026-12-06 收尾：显示全程已做成可复现命令。** `python run_demo.py --bringup` 从检查点续跑，",
    ">     在真实任务上下文里依次调用固件自己的 `init / claim / setmode(flag=1) / setlayers / drv_upload`；",
    ">     实测五步返回 0，提交寄存器写 1 次、DPU 捕获 1 帧（上传写 7,200 条），导出 `_analysis/frame_bringup.png`。",
    ">     代码 `k3ii/host/display_bringup.py`，回归 `tests/test_display_bringup.py`（5 项，缺检查点时跳过）。",
]
ls = ls[:idx] + new + ls[idx:]
io.open(p, 'w', encoding='utf-8', newline='').write(chr(10).join(ls))
print('README 行数 %d' % len(ls))
