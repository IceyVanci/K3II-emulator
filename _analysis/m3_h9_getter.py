# -*- coding: utf-8 -*-
# M3-H9: who calls the display table getter 0x024F1748, and do they post events?
import sys, os, bisect, collections
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
data = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
BASE = 0x02000000; N = len(data)
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
def sxt(v, b): return v - (1 << b) if v & (1 << (b-1)) else v
callers = collections.defaultdict(set)
for o in range(0, N-4, 4):
    w = int.from_bytes(data[o:o+4], 'little')
    if (w & 0x0F000000) != 0x0B000000: continue
    site = BASE + o
    tgt = (site + 8 + (sxt(w & 0xFFFFFF, 24) << 2)) & 0xFFFFFFFF
    if BASE <= tgt < BASE + N: callers[tgt].add(site)
GET = 0x024F1748
EVENT_API = (0x0212A6E0, 0x0214D2D8, 0x0214E030, 0x02150F60, 0x02150F78, 0x02150FF0)
cs = sorted(callers.get(GET, []))
print('callers of display table getter 0x%08X: %d' % (GET, len(cs)))
for c in cs[:20]:
    print('   site 0x%08X' % c)
print('')
print('do any of these callers sit in a function that also calls an event API?')
funcs = sorted(callers)
def encl(s):
    i = bisect.bisect_right(funcs, s) - 1
    return funcs[i] if i >= 0 else None
for c in cs[:20]:
    f = encl(c)
    ev = [('0x%08X' % e) for e in EVENT_API if e in callers and any(abs(e2 - f) < 0 for e2 in ())]
    print('   site 0x%08X in 0x%08X' % (c, f or -1))
