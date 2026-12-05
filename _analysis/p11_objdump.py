# -*- coding: utf-8 -*-
# P11：把槽 67 的上下文对象 0x40BBDBB8 整块 dump 出来，确认哪个字段是空。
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
OBJ = 0x40BBDBB8
print('槽 67 上下文对象 0x%08X 的字段（r4 = 0x%08X = 对象-8）' % (OBJ, OBJ - 8))
print('偏移   值            r4+偏移   备注')
for off in range(0, 0x30, 4):
    v = u32(OBJ + off)
    r4off = (OBJ - 8) + off
    note = ''
    if off == 0x10:
        note = '  <<< 代码读的是 [r4+0x18] = 这里，它是 0 -> blx 0'
    if off == 0x08:
        note = '  <<< [r4+0x10]'
    if off == 0x18:
        note = '  <<< [r4+0x20]'
    print('+0x%02X   0x%08X   0x%08X%s' % (off, v if v is not None else 0, r4off, note))
print('')
print('另：TCB+0x0C = 0x%08X（对象）' % int.from_bytes(bytes(mu.mem_read(0x409F8008 + 67 * 0xF0 + 0x0C, 4)), 'little'))
print('    +0x14 = 0x%08X   +0x18 = 0x%08X（这两个有值，构造函数写过）' % (u32(OBJ + 0x14) or 0, u32(OBJ + 0x18) or 0))
