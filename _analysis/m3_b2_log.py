# -*- coding: utf-8 -*-
# M3-B2: log the first non-SVC intno events with their last fetched PC.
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
for _ in range(60):
    r = core.run(max_ins=10_000, timeout_s=8.0)
    total += 10_000
    log = getattr(core, 'intr_log', [])
    if len(log) >= 12: break
    if r['reason'] != 'count': break
print('ran %d; counts=%s stop=%s pc=0x%08X' % (total, dict(sorted(r['svc'].items())[:6]), r['reason'], r['pc']))
log = getattr(core, 'intr_log', [])
print('first %d non-SVC intno events (intno, pc_at_exc, last_pc):' % len(log))
for item in log:
    print('   intno=%-3d pc=0x%08X last_pc=%s' % (item[0], item[1], ('0x%08X' % item[2]) if item[2] is not None else 'n/a'))
