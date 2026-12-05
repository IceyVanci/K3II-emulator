# -*- coding: utf-8 -*-
# Q6：表 B 的 44 个对象，它们的 +0x1C（事件位图）整场启动里被写过吗？
import sys, os, gc, collections
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_MEM_WRITE
from unicorn.arm_const import UC_ARM_REG_PC
from k3ii.engine import snapshot as S
from k3ii.engine.cpu import Cpu
TB, ST = 0x409F8008, 0xF0
TA, SA, NA = 0x40A01808, 0x20, 256
TB2, SB2, NB2 = 0x40A03808, 0x28, 128
img = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
cpu0, _ = S.restore(img, S.read(os.path.join(root, '_checkpoints', 'boot.k3s')), mode='strict', with_devices=True)
mu0 = cpu0.mu
def u32(mu, a):
    try: return int.from_bytes(bytes(mu.mem_read(a, 4)), 'little')
    except Exception: return None
objs_A, objs_B = set(), set()
for slot in range(96):
    t = TB + slot * ST
    try: st = bytes(mu0.mem_read(t + 0x3B, 1))[0]
    except Exception: break
    if st != 2: continue
    o = u32(mu0, t + 0x4C)
    if not (o and 0x40000000 <= o < 0x40C00000): continue
    if TA <= o < TA + NA * SA: objs_A.add(o)
    elif TB2 <= o < TB2 + NB2 * SB2: objs_B.add(o)
print('表 A 对象 %d 个；表 B 对象 %d 个' % (len(objs_A), len(objs_B)))
del cpu0; gc.collect()
cpu = Cpu(img, mode='strict', with_devices=True); cpu.timer_enable = True
cntA = collections.Counter(); cntB = collections.Counter()
exA = []; exB = []
def on_w(u, access, address, size, value, user):
    o = address & ~3
    if (o - 0x1C) in objs_A:
        cntA[o - 0x1C] += 1
        if len(exA) < 6: exA.append((cpu.ins, u.reg_read(UC_ARM_REG_PC), o - 0x1C, value & 0xFFFFFFFF))
    elif (o - 0x1C) in objs_B:
        cntB[o - 0x1C] += 1
        if len(exB) < 10: exB.append((cpu.ins, u.reg_read(UC_ARM_REG_PC), o - 0x1C, value & 0xFFFFFFFF))
for o in objs_A:
    cpu.mu.hook_add(UC_HOOK_MEM_WRITE, on_w, begin=o + 0x1C, end=o + 0x1F)
for o in objs_B:
    cpu.mu.hook_add(UC_HOOK_MEM_WRITE, on_w, begin=o + 0x1C, end=o + 0x1F)
cpu._stop_reason = ''
cpu.run(entry=0x02000200, max_ins=1_150_000_000)
print('')
print('表 A 的 +0x1C 被写 %d 次，涉及 %d 个对象' % (sum(cntA.values()), len(cntA)))
for ins, pc, o, v in exA:
    print('   ins=%-11d pc=0x%08X 对象0x%08X 位图=0x%08X' % (ins, pc, o, v))
print('')
print('表 B 的 +0x1C 被写 %d 次，涉及 %d 个对象' % (sum(cntB.values()), len(cntB)))
for ins, pc, o, v in exB:
    print('   ins=%-11d pc=0x%08X 对象0x%08X 位图=0x%08X' % (ins, pc, o, v))
if not cntB:
    print('   >>> 表 B 的事件位图整场启动一次都没被写过')
