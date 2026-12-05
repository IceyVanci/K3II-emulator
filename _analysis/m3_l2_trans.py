# -*- coding: utf-8 -*-
# M3-L2: record true ROM->blob call transitions.
import sys, os, collections
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_CODE
from k3ii.engine.cpu import Cpu
from k3ii.engine.secondcore import SecondCore
img = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
cpu = Cpu(img, mode='strict', with_devices=True); cpu.timer_enable = True
cpu.run(entry=0x02000200, max_ins=1_000_000)
core = SecondCore(cpu); core.reset()
core._unknown_intr_stop = True
WIN = (0xC0000000, 0xC0010000)
core.uc.mem_write(WIN[0], bytes(cpu.mu.mem_read(WIN[0], WIN[1] - WIN[0])))
uc = core.uc
BLO, BHI = 0x01002400, 0x01002400 + 0xD888
ROMLO, ROMHI = 0x02000000, 0x0300F000
calls = collections.Counter()
sites = {}
state = {'last': None}
def on_c(u, address, size, user):
    last = state['last']
    state['last'] = address
    if last is None: return
    if ROMLO <= last < ROMHI and BLO <= address < BHI:
        calls[address] += 1
        if address not in sites: sites[address] = last
uc.hook_add(UC_HOOK_CODE, on_c)
total = 0
for _ in range(30):
    r = core.run(max_ins=100_000, timeout_s=8.0)
    total += 100_000
    if r['reason'] != 'count': break
print('ran %d ccore ins; ROM->blob entry points: %d' % (total, len(calls)))
for a, n in calls.most_common(25):
    print('   entry 0x%08X (image 0x%08X) x%-4d  from ROM 0x%08X'
          % (a, a - BLO + 0x020DAC60, n, sites[a]))
