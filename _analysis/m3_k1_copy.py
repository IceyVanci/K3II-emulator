# -*- coding: utf-8 -*-
# M3-K1: find the code that copies the blob to 0x01002400 (source range + length).
import sys, os
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_MEM_WRITE
from unicorn.arm_const import (UC_ARM_REG_PC, UC_ARM_REG_R0, UC_ARM_REG_R1,
                               UC_ARM_REG_R2, UC_ARM_REG_R3, UC_ARM_REG_R4,
                               UC_ARM_REG_R5, UC_ARM_REG_R6, UC_ARM_REG_R7)
from k3ii.engine.cpu import Cpu
from k3ii.engine.secondcore import SecondCore
img = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
cpu = Cpu(img, mode='strict', with_devices=True); cpu.timer_enable = True
cpu.run(entry=0x02000200, max_ins=1_000_000)
core = SecondCore(cpu); core.reset()
WIN = (0xC0000000, 0xC0010000)
core.uc.mem_write(WIN[0], bytes(cpu.mu.mem_read(WIN[0], WIN[1] - WIN[0])))
uc = core.uc
records = []
def on_w(u, access, address, size, value, user):
    if len(records) < 8:
        regs = [u.reg_read(r) & 0xFFFFFFFF for r in
                (UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3,
                 UC_ARM_REG_R4, UC_ARM_REG_R5, UC_ARM_REG_R6, UC_ARM_REG_R7)]
        records.append((address & 0xFFFFFFFF, size, value & 0xFFFFFFFF,
                        u.reg_read(UC_ARM_REG_PC) & 0xFFFFFFFF, regs))
uc.hook_add(UC_HOOK_MEM_WRITE, on_w, begin=0x01002400, end=0x010023FF + 0x4000)
core.run(max_ins=420_000, timeout_s=30.0)
print('first writes into 0x01002400..: %d' % len(records))
for address, size, value, pc, regs in records:
    print('   [0x%08X] <- 0x%08X (%d)  pc=0x%08X' % (address, value, size, pc))
    print('      r0..r7: %s' % ['0x%08X' % r for r in regs])
