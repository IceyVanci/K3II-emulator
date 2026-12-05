# -*- coding: utf-8 -*-
# 甲-2：0x0212A810 是唤醒核心（遍历等待链、按掩码唤醒）。整场启动里谁调用它、用什么掩码？
import sys, os, collections
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import (UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R5,
                               UC_ARM_REG_LR, UC_ARM_REG_PC)
from k3ii.engine.cpu import Cpu
img = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
cpu = Cpu(img, mode='strict', with_devices=True); cpu.timer_enable = True
recs = []
bycaller = collections.Counter()
bymask = collections.Counter()
def on_c(u, address, size, user):
    lr = u.reg_read(UC_ARM_REG_LR)
    r1 = u.reg_read(UC_ARM_REG_R1); r5 = u.reg_read(UC_ARM_REG_R5)
    bycaller[lr] += 1
    bymask[r5 & 0xFFFFFFFF] += 1
    if len(recs) < 12:
        recs.append((cpu.ins, cpu.timer_ticks, lr, u.reg_read(UC_ARM_REG_R0), r1, r5))
cpu.mu.hook_add(UC_HOOK_CODE, on_c, begin=0x0212A810, end=0x0212A810)
cpu._stop_reason = ''
cpu.run(entry=0x02000200, max_ins=1_150_000_000)
print('A9 ins=%d ticks=%d' % (cpu.ins, cpu.timer_ticks))
print('0x0212A810 被调用 %d 次' % sum(bycaller.values()))
print('')
print('按返回地址（= 谁调的）：')
for lr, n in bycaller.most_common(10):
    print('   lr=0x%08X  %d 次' % (lr, n))
print('')
print('按掩码（r5）：')
for m, n in bymask.most_common(10):
    print('   mask=0x%08X  %d 次' % (m, n))
print('')
print('前 12 条：')
for ins, t, lr, r0, r1, r5 in recs:
    print('   ins=%-11d t=%-5d lr=0x%08X r0=0x%08X r1=0x%08X r5=0x%08X' % (ins, t, lr, r0 & 0xFFFFFFFF, r1 & 0xFFFFFFFF, r5 & 0xFFFFFFFF))
