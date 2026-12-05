# -*- coding: utf-8 -*-
# M3-I2: walk up from the 12 event posters; flag display-region and task-class owners.
import sys, os, bisect, collections, json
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
rows = json.load(open(os.path.join(here, 'task_classes.json'), encoding='utf-8'))
taskrun = {}
for r in rows:
    for k in (r['run'], r['run_raw']):
        taskrun[int(k, 16)] = (r['cls'], r['slots'])
POSTERS = [0x0214CC60, 0x0214CCF0, 0x0214D2D8, 0x0214E030, 0x0214FB80, 0x0214FD10,
           0x0214FFB0, 0x02150270, 0x02150398, 0x02150F60, 0x02150F78, 0x02150FF0]
def region(a):
    if 0x02400000 <= a < 0x02500000: return 'DISP/DRV'
    if 0x02140000 <= a < 0x02160000: return 'SVC-LAYER'
    return ''
for p in POSTERS:
    print('== poster 0x%08X ==' % p)
    seen = {p}
    cur = {p}
    for depth in (1, 2, 3):
        nxt = set()
        for f in sorted(cur):
            for c in sorted(callers.get(f, [])):
                e = encl(c)
                if e is None or e in seen: continue
                seen.add(e); nxt.add(e)
                tag = region(e)
                if e in taskrun:
                    tag = 'TASK %s slots=%s' % taskrun[e]
                print('   %d: 0x%08X -> 0x%08X %s' % (depth, f, e, tag))
        if not nxt: break
        cur = nxt
