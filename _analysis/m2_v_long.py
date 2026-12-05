# -*- coding: utf-8 -*-
# M2-V: long C-Core run with lr_pc; watch matrix sampling 0x010026D8 and other markers.
import sys, os, collections, time
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_CODE
from k3ii.engine.cpu import Cpu
from k3ii.engine.secondcore import SecondCore
img = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
limit = int(sys.argv[1]) if len(sys.argv) > 1 else 20_000_000
cpu = Cpu(img, mode='strict', with_devices=True)
cpu.timer_enable = True; cpu._stop_reason = ''
cpu.run(entry=0x02000200, max_ins=1_000_000)
core = SecondCore(cpu); core.reset()
WIN = (0xC0000000, 0xC0010000)
core.uc.mem_write(WIN[0], bytes(cpu.mu.mem_read(WIN[0], WIN[1] - WIN[0])))
uc = core.uc
WATCH = {0x010026D8: 'matrix_sample_stub', 0x0209BFE8: 'matrix_sample', 0x0209C720: 'collapse',
         0x020B4EC4: 'svc_dispatch'}
hits = collections.Counter(); first = {}
def mk(name):
    def f(u, a, sz, user):
        hits[name] += 1
        if name not in first: first[name] = total[0]
    return f
for a, n in WATCH.items():
    uc.hook_add(UC_HOOK_CODE, mk(n), begin=a, end=a)
total = [0]
t0 = time.time(); stop = None; r = None
while total[0] < limit:
    r = core.run(max_ins=100_000, timeout_s=8.0)
    total[0] += 100_000
    if r['reason'] != 'count':
        stop = ('reason=%s' % r['reason'], r['pc']); break
    if 0x40000000 <= r['pc'] < 0x40C00000:
        stop = ('dram', r['pc']); break
    if time.time() - t0 > 300:
        stop = ('timeout', r['pc']); break
print('ran %d ins in %.1fs; stop=%s' % (total[0], time.time() - t0, stop))
print('hits: %s' % dict(hits))
print('first ins of each: %s' % dict(first))
print('svc=%s unmapped=%d skips=%d' % (dict(list(r['svc'].items())[:8]), len(core.unmapped_pages), core.skips))
