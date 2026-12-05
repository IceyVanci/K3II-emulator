# -*- coding: utf-8 -*-
# M2-Y1: why does direct_table stop early? print reason/pc/guard.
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
core = SecondCore(cpu, svc_entry='direct_table'); core.reset()
WIN = (0xC0000000, 0xC0010000)
core.uc.mem_write(WIN[0], bytes(cpu.mu.mem_read(WIN[0], WIN[1] - WIN[0])))
total = 0
for chunk in range(1, 40):
    r = core.run(max_ins=50_000, timeout_s=8.0)
    total += 50_000
    print('  chunk=%-3d total=%-8d pc=0x%08X reason=%-20s guard=%s svc=%s'
          % (chunk, total, r['pc'], r['reason'], r['guard'], dict(list(r['svc'].items())[:4])))
    if r['reason'] != 'count': break
    if 0x40000000 <= r['pc'] < 0x40C00000: break
print('unmapped=%s skips=%d' % (core.unmapped_pages, core.skips))
