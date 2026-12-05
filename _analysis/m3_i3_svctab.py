# -*- coding: utf-8 -*-
# M3-I3: search the image for tables of pointers into the SVC/service region 0x0214C000-0x02151000.
import sys, os
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
data = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
BASE = 0x02000000
LO, HI = 0x0214C000, 0x02151000
runs = []
cur = []
for o in range(0, len(data) - 4, 4):
    v = int.from_bytes(data[o:o+4], 'little')
    if LO <= v < HI:
        cur.append((BASE + o, v))
    else:
        if len(cur) >= 4: runs.append(cur)
        cur = []
if len(cur) >= 4: runs.append(cur)
print('runs of >=4 consecutive service-region pointers: %d' % len(runs))
for run in runs[:8]:
    print('   at 0x%08X, %d entries:' % (run[0][0], len(run)))
    for a, v in run[:8]:
        print('      0x%08X = 0x%08X' % (a, v))
