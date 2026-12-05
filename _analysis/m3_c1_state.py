# -*- coding: utf-8 -*-
# M3-C1: full state at the auto-stop.
import sys, os
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from k3ii.engine.cpu import Cpu
from k3ii.engine.secondcore import SecondCore
img = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
cpu = Cpu(img, mode='strict', with_devices=True)
cpu.timer_enable = True; cpu._stop_reason = ''
cpu.run(entry=0x02000200, max_ins=1_000_000)
core = SecondCore(cpu); core.reset()
WIN = (0xC0000000, 0xC0010000)
core.uc.mem_write(WIN[0], bytes(cpu.mu.mem_read(WIN[0], WIN[1] - WIN[0])))
total = 0
r = None
for _ in range(200):
    r = core.run(max_ins=10_000, timeout_s=8.0)
    total += 10_000
    if getattr(core, 'unknown_intr', None) is not None: break
    if r['reason'] != 'count': break
ui = getattr(core, 'unknown_intr', None)
print('auto-stop after %d ins' % total)
print('  intno=%d pc=0x%08X last_pc=0x%08X cpsr=0x%08X sp=0x%08X' % ui)
print('  cpsr: mode=0x%02X T=%d I=%d F=%d'
      % (ui[3] & 0x1F, (ui[3] >> 5) & 1, (ui[3] >> 7) & 1, (ui[3] >> 6) & 1))
print('  bytes at 0x3C: %s' % bytes(core.uc.mem_read(0x3C, 8)).hex())
print('  bytes at 0x0100F3A4: %s' % bytes(core.uc.mem_read(0x0100F3A4, 8)).hex())
