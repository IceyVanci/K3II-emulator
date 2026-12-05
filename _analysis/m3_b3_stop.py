# -*- coding: utf-8 -*-
# M3-B3: with unknown-intno stopping, where does the C-Core halt?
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
print('ran %d; reason=%s pc=0x%08X counts=%s' % (total, r['reason'], r['pc'], dict(sorted(r['svc'].items())[:6])))
print('unknown_intr = %s' % (ui,))
if ui:
    print('  intno=%d  pc_at_exc=0x%08X  last_pc=0x%08X' % (ui[0], ui[1], ui[2] if ui[2] else 0))
