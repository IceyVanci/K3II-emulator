# -*- coding: utf-8 -*-
# M2-O3：谁把 0x40008120 写进 C-Core 用户栈（0x40032E80-0x40032EC0）？
import sys, os, collections
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_MEM_WRITE
from unicorn.arm_const import (UC_ARM_REG_CPSR, UC_ARM_REG_SP, UC_ARM_REG_LR, UC_ARM_REG_PC)
from k3ii.engine.cpu import Cpu
from k3ii.engine.secondcore import SecondCore
img = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
cpu = Cpu(img, mode='strict', with_devices=True)
cpu.timer_enable = True; cpu._stop_reason = ''
cpu.run(entry=0x02000200, max_ins=1_000_000)
core = SecondCore(cpu); core.reset()
WIN = (0xC0000000, 0xC0010000)
core.uc.mem_write(WIN[0], bytes(cpu.mu.mem_read(WIN[0], WIN[1] - WIN[0])))
uc = core.uc
LO, HI = 0x40032E00, 0x40032F00
hits = []
cnt = collections.Counter()
def on_w(u, access, address, size, value, user):
    if len(hits) < 40:
        hits.append((address, size, value & 0xFFFFFFFF, u.reg_read(UC_ARM_REG_PC) & 0xFFFFFFFF,
                     u.reg_read(UC_ARM_REG_CPSR) & 0xFFFFFFFF))
    cnt[(address, value & 0xFFFFFFFF)] += 1
uc.hook_add(UC_HOOK_MEM_WRITE, on_w, begin=LO, end=HI - 1)
bad = None
for step in range(1, 700):
    r = core.run(max_ins=1000, timeout_s=8.0)
    if 0x40000000 <= r['pc'] < 0x40C00000 and r['pc'] != 0:
        pass
    if r['reason'] != 'count':
        break
    if r['pc'] == 0x400086B4 or (0x40008000 <= r['pc'] < 0x4000A000 and step > 400):
        bad = (step, r['pc']); break
print('停止/进入 DRAM: %s' % (bad,))
print('该区间的写共 %d 次' % sum(cnt.values()))
print('')
print('前 40 条写（地址, 大小, 值, pc, cpsr）：')
for address, size, value, pc, cpsr in hits:
    mark = '   <<< 写了 0x40008120' if value == 0x40008120 else ''
    print('   [0x%08X] <- 0x%08X (%d)  pc=0x%08X cpsr=0x%08X%s' % (address, value, size, pc, cpsr, mark))
