# -*- coding: utf-8 -*-
# M3-D1: A-family waiters sorted by how many mask bits they are missing.
import sys, os, gc, collections
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_R1, UC_ARM_REG_R5
from k3ii.engine import snapshot as S
from k3ii.engine.cpu import Cpu
TB, ST = 0x409F8008, 0xF0
TA = 0x40A01808
img = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
cpu0, _ = S.restore(img, S.read(os.path.join(root, '_checkpoints', 'boot.k3s')), mode='strict', with_devices=True)
mu0 = cpu0.mu
def u32(mu, a):
    try: return int.from_bytes(bytes(mu.mem_read(a, 4)), 'little')
    except Exception: return None
waiters = []
for slot in range(96):
    t = TB + slot * ST
    try: st = bytes(mu0.mem_read(t + 0x3B, 1))[0]
    except Exception: break
    if st != 2: continue
    obj = u32(mu0, t + 0x4C)
    if not (obj and TA <= obj < TA + 256 * 0x20): continue
    waiters.append(dict(slot=slot, handle=(obj - TA) // 0x20 + 1,
                        mask=u32(mu0, t + 0x54) or 0, mode=u32(mu0, t + 0x58) or 0))
del cpu0; gc.collect()
cpu = Cpu(img, mode='strict', with_devices=True); cpu.timer_enable = True
got = collections.Counter()
def on_c(u, address, size, user):
    got[u.reg_read(UC_ARM_REG_R1) & 0xFFFFFFFF] |= (u.reg_read(UC_ARM_REG_R5) & 0xFFFFFFFF)
cpu.mu.hook_add(UC_HOOK_CODE, on_c, begin=0x0212A810, end=0x0212A810)
cpu._stop_reason = ''
cpu.run(entry=0x02000200, max_ins=1_150_000_000)
rows = []
for w in waiters:
    m = w['mask'] & 0xFFFFFFFF
    g = got.get(w['handle'], 0) & m
    miss = m & ~g & 0xFFFFFFFF
    rows.append((bin(miss).count('1'), w['slot'], w['handle'], m, w['mode'], g, miss))
rows.sort()
print('A-family waiters sorted by missing-bit count (%d rows):' % len(rows))
print('miss  slot  handle  mask         mode  got          missing')
for missn, slot, h, m, mode, g, miss in rows:
    print('%4d  %4d  %6d  0x%08X  %4d  0x%08X   0x%08X' % (missn, slot, h, m, mode, g, miss))
