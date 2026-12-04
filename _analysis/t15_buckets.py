# -*- coding: utf-8 -*-
# T-15：第二核的写，按 1MB 区域分桶，一眼看出它到底碰了哪些硬件块。
import sys, os, collections
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_MEM_WRITE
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
buckets = collections.Counter(); examples = {}
def on_w(u, access, address, size, value, user):
    b = address >> 20
    buckets[b] += 1
    examples.setdefault(b, (address, value & 0xFFFFFFFF, u.reg_read(UC_ARM_REG_PC)))
core.uc.hook_add(UC_HOOK_MEM_WRITE, on_w)
for step in range(1, 200):
    r = core.run(max_ins=10000, timeout_s=10.0)
    if r['reason'] != 'count': break
print('第二核跑了约 %d 条，停止=%s' % (step*10000, r['reason']))
print('')
print('%-12s %10s  %s' % ('1MB 区', '写次数', '首个例子（地址=值 pc）'))
total = 0
for b in sorted(buckets):
    a, v, p = examples[b]
    total += buckets[b]
    print('0x%03X00000  %10d  0x%08X=0x%08X pc=0x%08X' % (b, buckets[b], a, v, p))
print('')
print('合计 %d 次写，覆盖 %d 个 1MB 区' % (total, len(buckets)))
