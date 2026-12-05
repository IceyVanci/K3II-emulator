# -*- coding: utf-8 -*-
# M3-L1: enumerate blob entry points called from ROM during a longer C-Core run.
import sys, os, collections
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_LR
from k3ii.engine.cpu import Cpu
from k3ii.engine.secondcore import SecondCore
img = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
cpu = Cpu(img, mode='strict', with_devices=True); cpu.timer_enable = True
cpu.run(entry=0x02000200, max_ins=1_000_000)
core = SecondCore(cpu); core.reset()
core._unknown_intr_stop = True   # 本次实验不因未知 intno 停机
WIN = (0xC0000000, 0xC0010000)
core.uc.mem_write(WIN[0], bytes(cpu.mu.mem_read(WIN[0], WIN[1] - WIN[0])))
uc = core.uc
LO, HI = 0x01002400, 0x01002400 + 0xD888
entries = collections.Counter()
lrs = {}
def on_c(u, address, size, user):
    lr = u.reg_read(UC_ARM_REG_LR) & 0xFFFFFFFF
    if 0x02000000 <= lr < 0x0300F000:
        entries[address] += 1
        if address not in lrs: lrs[address] = lr
uc.hook_add(UC_HOOK_CODE, on_c, begin=LO, end=HI - 1)
total = 0
for _ in range(30):
    r = core.run(max_ins=100_000, timeout_s=8.0)
    total += 100_000
    if r['reason'] != 'count': break
print('ran %d ins (ccore); distinct blob entries called from ROM: %d' % (total, len(entries)))
for a, n in entries.most_common(20):
    print('   entry 0x%08X (image 0x%08X)  x%-6d  first lr=0x%08X'
          % (a, a - 0x01002400 + 0x020DAC60, n, lrs[a]))
