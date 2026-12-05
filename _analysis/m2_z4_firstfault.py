# -*- coding: utf-8 -*-
# M2-Z4: when does the FIRST prefetch abort happen (default entry)?
import sys, os
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from k3ii.engine.cpu import Cpu
from k3ii.engine.secondcore import SecondCore
img = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
mode = sys.argv[1] if len(sys.argv) > 1 else 'lr_pc'
cpu = Cpu(img, mode='strict', with_devices=True)
cpu.timer_enable = True; cpu._stop_reason = ''
cpu.run(entry=0x02000200, max_ins=1_000_000)
core = SecondCore(cpu, svc_entry=mode); core.reset()
WIN = (0xC0000000, 0xC0010000)
core.uc.mem_write(WIN[0], bytes(cpu.mu.mem_read(WIN[0], WIN[1] - WIN[0])))
total = 0
for _ in range(12):
    r = core.run(max_ins=25_000, timeout_s=8.0)
    total += 25_000
    ff = getattr(core, 'first_fault', None)
    if ff is not None:
        print('%s: first prefetch abort at pc=0x%08X (after ~%d ins), abort count=%d' % (mode, ff[0], total, r['svc'].get(3, 0)))
        break
if getattr(core, 'first_fault', None) is None:
    print('%s: no prefetch abort in %d ins; counts=%s' % (mode, total, dict(r['svc'])))
