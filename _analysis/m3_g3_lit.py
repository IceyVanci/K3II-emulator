# -*- coding: utf-8 -*-
# M3-G3: find image literals pointing into the handle-record table region.
import sys, os
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
data = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
BASE = 0x02000000
LO, HI = 0x40457000, 0x40458000
hits = []
for o in range(0, len(data) - 4, 4):
    v = int.from_bytes(data[o:o+4], 'little')
    if LO <= v < HI:
        hits.append((BASE + o, v))
print('image literals in 0x%08X-0x%08X: %d' % (LO, HI, len(hits)))
for a, v in hits[:20]:
    print('   0x%08X = 0x%08X' % (a, v))
