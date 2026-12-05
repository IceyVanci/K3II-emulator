# -*- coding: utf-8 -*-
# AS：EXIU（中断控制器 0xF8100000）在检查点态里启用了哪些中断线？
import sys, os
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from k3ii.engine import snapshot as S
img = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
cpu, _ = S.restore(img, S.read(os.path.join(root, '_checkpoints', 'boot.k3s')), mode='strict', with_devices=True)
mu = cpu.mu
def u32(a):
    try: return int.from_bytes(bytes(mu.mem_read(a, 4)), 'little')
    except Exception: return None
print('EXIU 区域非零寄存器：')
n = 0
for a in range(0xF8100000, 0xF8100800, 4):
    v = u32(a)
    if v is None: continue
    if v != 0:
        print('   [0x%08X] = 0x%08X' % (a, v))
        n += 1
        if n >= 60:
            print('   ...')
            break
print('')
print('已建模设备（基址 / 大小 / 类型）：')
for d in cpu.router.devices:
    print('   0x%08X  0x%-6X  %s' % (d.base, d.size, type(d).__name__))
