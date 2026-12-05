# -*- coding: utf-8 -*-
# B：从 66 个任务类的 run 方法**向下**做可达性，看哪些类“有能力发事件”（能到 event_set 一族）。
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
callees = collections.defaultdict(set)
for o in range(0, N-4, 4):
    w = int.from_bytes(data[o:o+4], 'little')
    if (w & 0x0F000000) != 0x0B000000: continue
    site = BASE + o
    tgt = (site + 8 + (sxt(w & 0xFFFFFF, 24) << 2)) & 0xFFFFFFFF
    if BASE <= tgt < BASE + N:
        f = encl(site)
        if f: callees[f].add(tgt)
POST = {0x0212A6E0, 0x0214D2D8, 0x0214E030, 0x02150F60, 0x02150F78, 0x02150FF0}
print('callees 表里 %d 个函数' % len(callees))
rows = json.load(open(os.path.join(here, 'task_classes.json'), encoding='utf-8'))
DISPATCHED = {0, 18, 19, 69, 73}
found = []
for r in rows:
    starts = [int(r['run'], 16), int(r['run_raw'], 16)]
    sl = r['slots']
    best = None
    for st in starts:
        seen = {st}; frontier = {st}; path = {st: [st]}
        hit = None
        for d in range(1, 9):
            nxt = set()
            for f in frontier:
                for g in callees.get(f, ()):
                    if g in seen: continue
                    seen.add(g); nxt.add(g)
                    path[g] = path[f] + [g]
                    if g in POST and hit is None: hit = (g, d, path[g])
            if hit: break
            frontier = nxt
            if not frontier: break
        if hit and (best is None or hit[1] < best[1]): best = hit
    if best:
        found.append((r['cls'], sl, r['run'], best))
print('')
print('== 66 个类里，8 层内能到达 event_set 一族的 ==')
if not found: print('   （一个都没有）')
for cls, sl, run, (g, d, p) in found:
    mark = '  【已派发】' if any(s in DISPATCHED for s in sl) else '  【从未派发】'
    print('   %s 槽%s run=%s  %d 层到 0x%08X%s' % (cls, sl, run, d, g, mark))
    print('      路径: %s' % ' -> '.join('0x%08X' % x for x in p))
