# -*- coding: utf-8 -*-
# P10：槽 67 的上下文对象 0x40BBDBB8，它的 +0x18 在整场启动里被谁写过？
import sys, os, collections
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_MEM_WRITE
from unicorn.arm_const import UC_ARM_REG_PC
from k3ii.engine.cpu import Cpu
img = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
OBJ = 0x40BBDBB8
LO, HI = OBJ, OBJ + 0x40
cpu = Cpu(img, mode='strict', with_devices=True)
cpu.timer_enable = True
recs = []
byoff = collections.Counter()
def on_w(u, access, address, size, value, user):
    off = address - OBJ
    byoff[off] += 1
    if len(recs) < 60:
        recs.append((cpu.ins, cpu.timer_ticks, u.reg_read(UC_ARM_REG_PC), off, value & 0xFFFFFFFF))
cpu.mu.hook_add(UC_HOOK_MEM_WRITE, on_w, begin=LO, end=HI - 1)
cpu._stop_reason = ''
cpu.run(entry=0x02000200, max_ins=1_150_000_000)
print('A9 跑到 ins=%d ticks=%d' % (cpu.ins, cpu.timer_ticks))
print('对象 0x%08X..0x%08X 被写 %d 次，涉及偏移: %s'
      % (LO, HI, sum(byoff.values()), dict(sorted(byoff.items()))))
print('')
print('前 40 条写：')
for ins, t, pc, off, v in recs[:40]:
    print('   ins=%-11d t=%-5d pc=0x%08X  [+0x%02X] = 0x%08X' % (ins, t, pc, off, v))
print('')
print('+0x18 被写次数 =', byoff.get(0x18, 0))
