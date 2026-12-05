import io, sys
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
p = 'README.md'
ls = io.open(p, encoding='utf-8').read().split(chr(10))
i = None
for k, ln in enumerate(ls):
    if '它由从未被投递的事件驱动' in ln:
        i = k; break
assert i is not None, '锚点没找到'
add = [
 '>   * **已修好的硬件缺口（2026-12-06）**：DPU ID 寄存器 `0x20800514` 按固件期望读作 `0x20`（模型假设 H-DPU-3）后，' ,
 '>     显示模块 init `0x024F3100` **首次返回 0** 并真的创建两个内核对象；`setmode 0x024F320C` 仍需要任务上下文，' ,
 '>     而 init/setmode 的调用者在七个事件位用例里命中数全为 0 —— 缺的是那个从未被调度的服务层。' ,
]
ls = ls[:i+1] + add + ls[i+1:]
txt = chr(10).join(ls).replace('# 164 项', '# 165 项')
io.open(p, 'w', encoding='utf-8', newline='').write(txt)
print('README 已更新，行数 %d' % len(ls))
