# -*- coding: utf-8 -*-
# AV：用影子内存写钩子看 8 个使能寄存器各自在**什么时刻**被写成什么。
import sys, os, collections
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_MEM_WRITE
from unicorn.arm_const import UC_ARM_REG_PC
from k3ii.engine.cpu import Cpu
img = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
cpu = Cpu(img, mode='strict', with_devices=True); cpu.timer_enable = True
LO, HI = 0xF8101100, 0xF8101120
recs = collections.defaultdict(list)
order = []
def on_w(u, access, address, size, value, user):
    if len(order) < 60:
        order.append((cpu.ins, cpu.timer_ticks, u.reg_read(UC_ARM_REG_PC), address, value & 0xFFFFFFFF, size))
    recs[address].append((cpu.ins, value & 0xFFFFFFFF))
cpu.mu.hook_add(UC_HOOK_MEM_WRITE, on_w, begin=LO, end=HI - 1)
cpu._stop_reason = ''
cpu.run(entry=0x02000200, max_ins=1_150_000_000)
print('跑到 ins=%d ticks=%d' % (cpu.ins, cpu.timer_ticks))
print('')
print('按寄存器的写入次数与首次/末次时间：')
for a in range(LO, HI, 4):
    lst = recs.get(a, [])
    if not lst:
        print('   [0x%08X]  从未被写' % a)
        continue
    print('   [0x%08X]  写 %d 次；首次 ins=%d 值=0x%08X；末次 ins=%d 值=0x%08X'
          % (a, len(lst), lst[0][0], lst[0][1], lst[-1][0], lst[-1][1]))
print('')
print('写入事件时间线（前 60 条）：')
for ins, t, pc, a, v, sz in order:
    print('   ins=%-11d t=%-6d pc=0x%08X [0x%08X] <- 0x%08X (%d)' % (ins, t, pc, a, v, sz))
