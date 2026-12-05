# -*- coding: utf-8 -*-
# P13：直接盯住 0x40BBDBC8（= 槽67 上下文对象 +0x10）这一个地址，看整场启动谁写过它。
import sys, os, collections
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_MEM_WRITE
from unicorn.arm_const import UC_ARM_REG_PC
from k3ii.engine.cpu import Cpu
data = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
BASE = 0x02000000
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
img = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
TARGET = 0x40BBDBC8
cpu = Cpu(img, mode='strict', with_devices=True)
cpu.timer_enable = True
recs = []
def on_w(u, access, address, size, value, user):
    if len(recs) < 40:
        recs.append((cpu.ins, cpu.timer_ticks, u.reg_read(UC_ARM_REG_PC), address, value & 0xFFFFFFFF, size))
cpu.mu.hook_add(UC_HOOK_MEM_WRITE, on_w, begin=TARGET, end=TARGET + 3)
cpu._stop_reason = ''
cpu.run(entry=0x02000200, max_ins=1_150_000_000)
print('A9 ins=%d ticks=%d' % (cpu.ins, cpu.timer_ticks))
print('0x%08X（槽67 上下文对象 +0x10）被写 %d 次' % (TARGET, len(recs)))
for ins, t, pc, a, v, size in recs:
    print('   ins=%-11d t=%-5d pc=0x%08X  size=%d  value=0x%08X' % (ins, t, pc, size, v))
print('')
last = recs[-1][4] if recs else None
print('最终值 = %s' % ('0x%08X' % last if last is not None else '（从未被写）'))
