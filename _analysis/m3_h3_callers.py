# -*- coding: utf-8 -*-
# M3-H3: who calls the "create object and remember handle" wrappers?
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
for tgt in (0x0270C3CC, 0x0270C390, 0x024AD000, 0x0212A520, 0x0212A448):
    cs = sorted(callers.get(tgt, []))
    print('0x%08X: %d callers %s' % (tgt, len(cs), ['0x%08X' % c for c in cs[:10]]))
