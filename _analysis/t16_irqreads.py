# -*- coding: utf-8 -*-
# T-16：第二核会读中断控制器吗？（H-IRQ-1 的第一步验证）
import sys, os, collections
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_MEM_READ
from unicorn.arm_const import UC_ARM_REG_PC
from k3ii.engine.cpu import Cpu
from k3ii.engine.secondcore import SecondCore
img = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
WIN = (0xC0000000, 0xC0010000); DRAM = (0x40000000, 0x40C00000)
cpu = Cpu(img, mode='strict', with_devices=True); cpu.timer_enable = True
cpu._stop_reason = ''; cpu.run(entry=0x02000200, max_ins=1_000_000)
core = SecondCore(cpu); core.reset()
core.uc.mem_write(WIN[0], bytes(cpu.mu.mem_read(WIN[0], WIN[1]-WIN[0])))
core.uc.mem_write(DRAM[0], bytes(cpu.mu.mem_read(DRAM[0], DRAM[1]-DRAM[0])))
reads = collections.Counter(); pcs = {}
def on_r(u, access, address, size, value, user):
    reads[address] += 1
    pcs.setdefault(address, u.reg_read(UC_ARM_REG_PC))
core.uc.hook_add(UC_HOOK_MEM_READ, on_r, begin=0xF8100000, end=0xF81FFFFF)
for step in range(1, 200):
    r = core.run(max_ins=10000, timeout_s=10.0)
    if r['reason'] != 'count': break
print('第二核跑了约 %d 条，停止=%s' % (step*10000, r['reason']))
print('读中断控制器 %d 次，%d 个不同地址' % (sum(reads.values()), len(reads)))
for a, n in reads.most_common(15):
    print('   0x%08X  %d 次  pc=0x%08X' % (a, n, pcs[a]))
if not reads: print('   >>> 它一次都没读过中断控制器')
