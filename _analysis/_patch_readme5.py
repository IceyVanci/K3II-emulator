import io, sys
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
p = 'README.md'
ls = io.open(p, encoding='utf-8').read().split(chr(10))
i = None
for k, ln in enumerate(ls):
    if '门禁链现已逐级定位到第 4 级' in ln:
        i = k; break
assert i is not None, '锚点没找到'
add = [
 '>   * **2026-12-06 晚：上传全链已走通。** `init -> claim -> setmode(flag=1) -> setlayers -> drv_upload -> layer_upload`',
 '>     全部返回 0，提交寄存器 `0x2080001C` 被写 1 次、DPU 捕获 1 帧（上传写 7,200 条），',
 '>     产物 `_analysis/frame_natural.png`，脚本 `_analysis/natural_frame.py`。',
 '>     关键发现：`setmode` 的**第一个参数**就是模块状态 `+0x0C`（`0x024F348C`），以前一直传 0。',
 '>     仍缺：应用层把描述符 `0x40B6280C` 填起来（现在 `+0x10 = -8`、宽 4），以及帧内容（全 0）。',
]
ls = ls[:i+1] + add + ls[i+1:]
io.open(p, 'w', encoding='utf-8', newline='').write(chr(10).join(ls))
print('README -> %d 行' % len(ls))
