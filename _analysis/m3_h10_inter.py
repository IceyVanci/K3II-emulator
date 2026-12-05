# -*- coding: utf-8 -*-
# M3-H10: intersect {functions using display table} with {functions calling event APIs}.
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
ev_funcs = set()
for e in EVENT_API:
    for site in callers.get(e, []):
        f = encl(site)
        if f: ev_funcs.add(f)
tbl_funcs = set()
for site in callers.get(0x024F1748, []):
    f = encl(site)
    if f: tbl_funcs.add(f)
inter = ev_funcs & tbl_funcs
print('functions calling an event API: %d' % len(ev_funcs))
print('functions using the display table: %d' % len(tbl_funcs))
print('intersection: %d -> %s' % (len(inter), ['0x%08X' % f for f in sorted(inter)[:12]]))
