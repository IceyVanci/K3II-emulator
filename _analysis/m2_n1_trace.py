# -*- coding: utf-8 -*-
# M2-N1/N2：C-Core 跑飞点逐指令追迹（带寄存器），并查 lr = pc+4 的来源。
import sys, os, collections
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import (UC_ARM_REG_PC, UC_ARM_REG_CPSR, UC_ARM_REG_SP,
                               UC_ARM_REG_LR, UC_ARM_REG_R0, UC_ARM_REG_R1,
                               UC_ARM_REG_R2, UC_ARM_REG_R3)
from k3ii.engine.cpu import Cpu
from k3ii.engine.secondcore import SecondCore
IMG = os.path.join(here, 'p0_image.bin')
data = open(IMG, 'rb').read()
cpu = Cpu(data, mode='strict', with_devices=True)
cpu.timer_enable = True; cpu._stop_reason = ''
cpu.run(entry=0x02000200, max_ins=1_000_000)
core = SecondCore(cpu); core.reset()
WIN = (0xC0000000, 0xC0010000)
core.uc.mem_write(WIN[0], bytes(cpu.mu.mem_read(WIN[0], WIN[1] - WIN[0])))
ring = collections.deque(maxlen=80)
def on_c(u, address, size, user):
    ring.append((address, u.reg_read(UC_ARM_REG_CPSR), u.reg_read(UC_ARM_REG_SP),
                 u.reg_read(UC_ARM_REG_LR), u.reg_read(UC_ARM_REG_R0),
                 u.reg_read(UC_ARM_REG_R1), u.reg_read(UC_ARM_REG_R2),
                 u.reg_read(UC_ARM_REG_R3)))
core.uc.hook_add(UC_HOOK_CODE, on_c, begin=0x00000000, end=0xFFFFFFFF)
bad = None
for step in range(1, 1500):
    r = core.run(max_ins=2000, timeout_s=8.0)
    pc = r['pc']
    if 0x40000000 <= pc < 0x40C00000:
        bad = (step, pc); break
    if r['reason'] != 'count':
        print('提前停: step=%d pc=0x%08X reason=%s' % (step, pc, r['reason'])); break
print('跑飞: step=%d pc=0x%08X' % bad if bad else '未在 1500 步内跑飞')
print('')
print('最后 40 条指令（pc, cpsr, sp, lr）：')
for a, cpsr, sp, lr, r0, r1, r2, r3 in list(ring)[-40:]:
    print('   0x%08X cpsr=0x%08X sp=0x%08X lr=0x%08X r0=0x%08X r1=0x%08X r2=0x%08X r3=0x%08X'
          % (a, cpsr, sp, lr, r0, r1, r2, r3))
