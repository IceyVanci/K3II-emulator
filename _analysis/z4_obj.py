# -*- coding: utf-8 -*-
# Z4：描述符对象 0x40B6280C 的字段 —— 关键在 +0x10（被用于尺寸比较，实测是 0xFFFFFFF8）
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
    except Exception: return -1
for base in (0x40B6280C, 0x40B62868, 0x40B627D0):
    print('对象 0x%08X：' % base)
    for off in range(0, 0x28, 4):
        v = u32(base + off)
        note = ''
        if v & 0x80000000: note = '   <<< 负数/异常值'
        print('   +0x%02X = 0x%08X%s' % (off, v, note))
    print('')
