# -*- coding: utf-8 -*-
# 甲-7：槽 77 的 TCB = 0x409FC838（由对象等待链头确认）。整场启动里它被写过什么？
import sys, os, collections
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_MEM_WRITE
from unicorn.arm_const import UC_ARM_REG_PC
from k3ii.engine.cpu import Cpu
img = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
TCB = 0x409F8388
# 修正：槽 77 的 TCB 由 j6 实测得到（对象等待链头指向它）
TCB = 0x409FC838
LO, HI = TCB, TCB + 0xE8
cpu = Cpu(img, mode='strict', with_devices=True); cpu.timer_enable = True
byoff = collections.Counter(); first = {}
def on_w(u, access, address, size, value, user):
    off = address - TCB
    byoff[off] += 1
    if off not in first: first[off] = (cpu.ins, cpu.timer_ticks, u.reg_read(UC_ARM_REG_PC), value & 0xFFFFFFFF)
cpu.mu.hook_add(UC_HOOK_MEM_WRITE, on_w, begin=LO, end=HI - 1)
cpu._stop_reason = ''
cpu.run(entry=0x02000200, max_ins=1_150_000_000)
print('TCB 0x%08X 在整场启动里被写 %d 次' % (TCB, sum(byoff.values())))
print('')
print('偏移   次数  首次(ins/t/pc/值)')
for off in sorted(byoff):
    ins, t, pc, v = first[off]
    tag = ''
    if off == 0x3B: tag = '  <- 状态'
    if off == 0xE0: tag = '  <- 保存的 SP'
    if off in (0x40, 0x70): tag = '  <- 派发字段'
    print('+0x%02X  %5d  ins=%-11d t=%-5d pc=0x%08X 值=0x%08X%s' % (off, byoff[off], ins, t, pc, v, tag))
