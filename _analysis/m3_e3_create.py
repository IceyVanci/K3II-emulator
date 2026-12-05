# -*- coding: utf-8 -*-
# M3-E3: who CREATES the display trio's wait objects? watch writes during boot.
import sys, os
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_MEM_WRITE
from unicorn.arm_const import UC_ARM_REG_PC
from k3ii.engine.cpu import Cpu
img = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
cpu = Cpu(img, mode='strict', with_devices=True); cpu.timer_enable = True
OBJS = [('105', 0x40A02508), ('106', 0x40A02528), ('107', 0x40A02548)]
recs = []
def on_w(u, access, address, size, value, user):
    if len(recs) < 60:
        recs.append((cpu.ins, cpu.timer_ticks, u.reg_read(UC_ARM_REG_PC) & 0xFFFFFFFF,
                     address, value & 0xFFFFFFFF, size))
for _n, o in OBJS:
    cpu.mu.hook_add(UC_HOOK_MEM_WRITE, on_w, begin=o, end=o + 0x1F)
cpu._stop_reason = ''
cpu.run(entry=0x02000200, max_ins=1_150_000_000)
print('writes to the three objects: %d (capped 60)' % len(recs))
for ins, t, pc, a, v, sz in recs:
    print('   ins=%-11d t=%-6d pc=0x%08X [0x%08X] = 0x%08X (%d)' % (ins, t, pc, a, v, sz))
