# -*- coding: utf-8 -*-
# P0'-c：补上表 B（基址 0x40A03808、步长 0x28）的句柄换算，把 83 个等待者全部覆盖。
import sys, os, gc, collections
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_R1, UC_ARM_REG_R5
from k3ii.engine import snapshot as S
from k3ii.engine.cpu import Cpu
TB, ST = 0x409F8008, 0xF0
TA, SA, NA = 0x40A01808, 0x20, 256
T2b, S2b, N2b = 0x40A03808, 0x28, 128
img = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
cpu0, _ = S.restore(img, S.read(os.path.join(root, '_checkpoints', 'boot.k3s')), mode='strict', with_devices=True)
mu0 = cpu0.mu
def u32(mu, a):
    try: return int.from_bytes(bytes(mu.mem_read(a, 4)), 'little')
    except Exception: return None
def h_of(obj):
    if obj is None: return (-1, '?')
    if TA <= obj < TA + NA * SA: return ((obj - TA) // SA + 1, 'A')
    if T2b <= obj < T2b + N2b * S2b: return ((obj - T2b) // S2b + 1, 'B')
    return (-1, '?')
waiters = []
for slot in range(96):
    t = TB + slot * ST
    try: st = bytes(mu0.mem_read(t + 0x3B, 1))[0]
    except Exception: break
    if st != 2: continue
    obj = u32(mu0, t + 0x4C)
    if not (obj and 0x40000000 <= obj < 0x40C00000): continue
    h, tbl = h_of(obj)
    waiters.append(dict(slot=slot, obj=obj, h=h, tbl=tbl,
                        mask=u32(mu0, t + 0x54) or 0, mode=u32(mu0, t + 0x58) or 0))
cnt = collections.Counter(w['tbl'] for w in waiters)
print('等待者 %d 个，归属：%s' % (len(waiters), dict(cnt)))
for tbl in ('A', 'B'):
    sub = [w for w in waiters if w['tbl'] == tbl]
    if not sub: continue
    print('')
    print('== 表 %s 的 %d 个（前 12）==' % (tbl, len(sub)))
    print('槽  句柄  对象        等待字段(+0x54)  模式(+0x58)')
    for w in sub[:12]:
        print('%2d   %4d  0x%08X  0x%08X      %d' % (w['slot'], w['h'], w['obj'], w['mask'], w['mode']))
    masks = collections.Counter(w['mask'] for w in sub)
    print('   掩码取值分布（前 6）：%s' % [(('0x%08X' % k), v) for k, v in masks.most_common(6)])
