# -*- coding: utf-8 -*-
# M3-K2: find the blob's entry (first execution inside 0x01002400+).
import sys, os
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_CPSR, UC_ARM_REG_SP, UC_ARM_REG_LR
from k3ii.engine.cpu import Cpu
from k3ii.engine.secondcore import SecondCore
img = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
BASE = 0x02000000
cpu = Cpu(img, mode='strict', with_devices=True); cpu.timer_enable = True
cpu.run(entry=0x02000200, max_ins=1_000_000)
core = SecondCore(cpu); core.reset()
WIN = (0xC0000000, 0xC0010000)
core.uc.mem_write(WIN[0], bytes(cpu.mu.mem_read(WIN[0], WIN[1] - WIN[0])))
uc = core.uc
BLOB_LO, BLOB_HI = 0x01002400, 0x01002400 + 0xD888
first = []
def on_c(u, address, size, user):
    if BLOB_LO <= address < BLOB_HI and len(first) < 12:
        first.append((cpu.ins, address, u.reg_read(UC_ARM_REG_CPSR) & 0xFFFFFFFF,
                      u.reg_read(UC_ARM_REG_SP) & 0xFFFFFFFF,
                      u.reg_read(UC_ARM_REG_LR) & 0xFFFFFFFF))
uc.hook_add(UC_HOOK_CODE, on_c, begin=BLOB_LO, end=BLOB_HI - 1)
core.run(max_ins=420_000, timeout_s=30.0)
print('blob range: image 0x%08X .. 0x%08X  (size 0xD888) -> ccore 0x%08X .. 0x%08X'
      % (0x020DAC60, 0x020DAC60 + 0xD888, BLOB_LO, BLOB_HI))
print('first executions inside the blob: %d' % len(first))
for ins, address, cpsr, sp, lr in first:
    print('   ins=%-9d pc=0x%08X cpsr=0x%08X(mode 0x%02X) sp=0x%08X lr=0x%08X'
          % (ins, address, cpsr, cpsr & 0x1F, sp, lr))
