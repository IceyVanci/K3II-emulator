# -*- coding: utf-8 -*-
# R5：表 B 的等待语义不同 —— 先看它的等待任务 TCB 在 +0x40..+0x70 都放了什么，与表 A 对照。
import sys, os
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from k3ii.engine import snapshot as S
img = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
cpu, _ = S.restore(img, S.read(os.path.join(root, '_checkpoints', 'boot.k3s')), mode='strict', with_devices=True)
mu = cpu.mu
TB, ST = 0x409F8008, 0xF0
def u32(a):
    try: return int.from_bytes(bytes(mu.mem_read(a, 4)), 'little')
    except Exception: return -1
def u8(a):
    try: return bytes(mu.mem_read(a, 1))[0]
    except Exception: return -1
print('偏移   表A 槽2            表B 槽3            表B 槽5')
for off in range(0x40, 0x70, 4):
    a = u32(TB + 2 * ST + off); b = u32(TB + 3 * ST + off); c = u32(TB + 5 * ST + off)
    print('+0x%02X   0x%08X        0x%08X        0x%08X' % (off, a, b, c))
print('')
for slot in (2, 3, 5):
    t = TB + slot * ST
    print('槽 %d：状态=%d 优先级=%d 等待对象=0x%08X' % (slot, u8(t + 0x3B), u8(t + 0x3A), u32(t + 0x4C)))
    print('      栈范围大约 0x%08X（保存的 SP）' % u32(t + 0xE0))
