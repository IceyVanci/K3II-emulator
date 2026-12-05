# -*- coding: utf-8 -*-
# S1-a：event_set 0x0212A6E0 及其 5 个包装，在镜像里到底有没有静态调用者？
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
funcs = sorted(callers)
def encl(s):
    i = bisect.bisect_right(funcs, s) - 1
    return funcs[i] if i >= 0 else None
TARGETS = [(0x0212A6E0, 'event_set'), (0x0214D2D8, 'w1'), (0x0214E030, 'w2'),
           (0x02150F60, 'w3(bit0)'), (0x02150F78, 'w4(req/ack)'), (0x02150FF0, 'w5(bit1)'),
           (0x0213F270, 'wake_all'), (0x0212A9C8, 'event_wait'), (0x0212A950, 'event_wait2')]
for t, name in TARGETS:
    cs = sorted(callers.get(t, []))
    print('%-14s 0x%08X : %d 个静态调用点' % (name, t, len(cs)))
    byf = collections.Counter(encl(c) for c in cs)
    for f, n in byf.most_common(8):
        print('      调用者函数 0x%08X  %d 处' % (f or -1, n))
    print('')
