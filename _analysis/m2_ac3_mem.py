# -*- coding: utf-8 -*-
# M2-AC3: what is in memory at the faulting address at the moment of the abort?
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
for _ in range(140):
    r = core.run(max_ins=10_000, timeout_s=8.0)
    total += 10_000
    if getattr(core, 'first_fault', None) is not None: break
ff = getattr(core, 'first_fault', None)
if ff is None:
    print('no abort in %d; counts=%s' % (total, dict(r['svc'])))
else:
    pc, last, ins, mem = ff
    print('first prefetch abort after ~%d ins' % total)
    print('  PC at exception  = 0x%08X' % pc)
    print('  LAST fetched PC  = %s' % (('0x%08X' % last) if last is not None else 'n/a'))
    print('  bytes at PC      = %s' % (mem.hex() if mem else 'unreadable'))
    if mem:
        print('  word at PC       = 0x%08X' % int.from_bytes(mem, 'little'))
