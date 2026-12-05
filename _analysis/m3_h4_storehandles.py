# -*- coding: utf-8 -*-
# M3-H4: after creation, where do the values 105/106/107 get stored?
import sys, os
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_MEM_WRITE
from unicorn.arm_const import UC_ARM_REG_PC, UC_ARM_REG_LR, UC_ARM_REG_SP
from k3ii.engine.cpu import Cpu
img = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
cpu = Cpu(img, mode='strict', with_devices=True); cpu.timer_enable = True
LO, HI = 2_624_000, 2_760_000
WANT = (105, 106, 107)
recs = []
def on_w(u, access, address, size, value, user):
    if not (LO <= cpu.ins <= HI): return
    v = value & 0xFFFFFFFF
    if v not in WANT: return
    if len(recs) < 60:
        recs.append((cpu.ins, v, address & 0xFFFFFFFF, size,
                     u.reg_read(UC_ARM_REG_PC) & 0xFFFFFFFF,
                     u.reg_read(UC_ARM_REG_SP) & 0xFFFFFFFF))
cpu.mu.hook_add(UC_HOOK_MEM_WRITE, on_w, begin=0x40000000, end=0x40BFFFFF)
cpu._stop_reason = ''
cpu.run(entry=0x02000200, max_ins=HI + 1000)
print('writes of 105/106/107 in ins [%d,%d]: %d' % (LO, HI, len(recs)))
for ins, v, a, sz, pc, sp in recs:
    print('   ins=%-9d value=%-4d -> [0x%08X] (%d)  pc=0x%08X sp=0x%08X' % (ins, v, a, sz, pc, sp))
