# -*- coding: utf-8 -*-
# M3-E5: reconstruct the call chain that creates the three display objects (ins 2.60M-2.74M).
import sys, os
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_PC, UC_ARM_REG_LR
from k3ii.engine.cpu import Cpu
img = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
cpu = Cpu(img, mode='strict', with_devices=True); cpu.timer_enable = True
WATCH = {0x0212A448: 'obj-create', 0x0214CBA0: 'site-A', 0x0214EB6C: 'site-B',
         0x02150F00: 'site-C', 0x0214C8A4: 'fn-A', 0x0214EABC: 'fn-B', 0x02150EF4: 'fn-C'}
IN_LO, IN_HI = 2_600_000, 2_740_000
seq = []
def mk(n):
    def f(u, a, sz, user):
        if IN_LO <= cpu.ins <= IN_HI and len(seq) < 200:
            seq.append((cpu.ins, n, u.reg_read(UC_ARM_REG_LR) & 0xFFFFFFFF))
    return f
for a, n in WATCH.items():
    cpu.mu.hook_add(UC_HOOK_CODE, mk(n), begin=a, end=a)
cpu._stop_reason = ''
cpu.run(entry=0x02000200, max_ins=IN_HI + 1000)
print('events in window: %d' % len(seq))
for ins, n, lr in seq[:60]:
    print('   ins=%-11d %-10s lr=0x%08X' % (ins, n, lr))
