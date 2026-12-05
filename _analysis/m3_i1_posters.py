# -*- coding: utf-8 -*-
# M3-I1: who calls the 12 functions that post events?
import sys, os, bisect, collections
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
data = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
BASE = 0x02000000; N = len(data)
def sxt(v, b): return v - (1 << b) if v & (1 << (b-1)) else v
callers = collections.defaultdict(set)
for o in range(0, N-4, 4):
    w = int.from_bytes(data[o:o+4], 'little')
    if (w & 0x0F000000) != 0x0B000000: continue
    site = BASE + o
    tgt = (site + 8 + (sxt(w & 0xFFFFFF, 24) << 2)) & 0xFFFFFFFF
    if BASE <= tgt < BASE + N: callers[tgt].add(site)
funcs = sorted(callers)
def encl(s):
    i = bisect.bisect_right(funcs, s) - 1
    return funcs[i] if i >= 0 else None
EVENT_API = (0x0212A6E0, 0x0214D2D8, 0x0214E030, 0x02150F60, 0x02150F78, 0x02150FF0)
ev_funcs = {}
for e in EVENT_API:
    for site in callers.get(e, []):
        f = encl(site)
        if f: ev_funcs.setdefault(f, set()).add(e)
print('event-posting functions: %d' % len(ev_funcs))
for f in sorted(ev_funcs):
    cs = sorted(callers.get(f, []))
    print('  0x%08X uses %s ; callers(%d): %s'
          % (f, ['0x%08X' % e for e in sorted(ev_funcs[f])], len(cs), ['0x%08X' % c for c in cs[:6]]))
