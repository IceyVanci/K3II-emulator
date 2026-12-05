# -*- coding: utf-8 -*-
# S1-f：从「稳态里真正在跑的那几个任务」向下做可达性，看它们能不能到达 event_set。
import sys, os, bisect, collections, json
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
data = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
BASE = 0x02000000; N = len(data)
def sxt(v, b): return v - (1 << b) if v & (1 << (b-1)) else v
callees = collections.defaultdict(set)
callers = collections.defaultdict(set)
for o in range(0, N-4, 4):
    w = int.from_bytes(data[o:o+4], 'little')
    if (w & 0x0F000000) != 0x0B000000: continue
    site = BASE + o
    tgt = (site + 8 + (sxt(w & 0xFFFFFF, 24) << 2)) & 0xFFFFFFFF
    if BASE <= tgt < BASE + N:
        callers[tgt].add(site)
funcs = sorted(callers)
def encl(s):
    i = bisect.bisect_right(funcs, s) - 1
    return funcs[i] if i >= 0 else None
for o in range(0, N-4, 4):
    w = int.from_bytes(data[o:o+4], 'little')
    if (w & 0x0F000000) != 0x0B000000: continue
    site = BASE + o
    tgt = (site + 8 + (sxt(w & 0xFFFFFF, 24) << 2)) & 0xFFFFFFFF
    if BASE <= tgt < BASE + N:
        f = encl(site)
        if f: callees[f].add(tgt)
POSTERS = set()
frontier = {0x0212A6E0, 0x0214D2D8, 0x0214E030, 0x02150F60, 0x02150F78, 0x02150FF0}
POSTERS |= frontier
for _ in range(6):
    nxt = set()
    for f in frontier:
        for c in callers.get(f, []):
            e = encl(c)
            if e and e not in POSTERS: POSTERS.add(e); nxt.add(e)
    frontier = nxt
rows = json.load(open(os.path.join(here, 'task_classes.json'), encoding='utf-8'))
RUNNERS = {}
for r in rows:
    for s in r['slots']:
        if s in (18, 19, 69, 73):
            RUNNERS[int(r['run'], 16)] = 'slot %d (%s)' % (s, r['cls'])
RUNNERS[0x02544CBC] = 'slot 0 (idle 任务体)'
print('已知在跑的入口：%s' % {'0x%08X' % k: v for k, v in RUNNERS.items()})
print('')
reach = set(); frontier = set(RUNNERS)
for depth in range(1, 8):
    nxt = set()
    for f in frontier:
        for g in callees.get(f, ()):
            if g not in reach:
                reach.add(g); nxt.add(g)
    frontier = nxt
    if not frontier: break
    inter = reach & POSTERS
    if inter:
        print('%d 层就能到达 posters：%s' % (depth, ['0x%08X' % x for x in sorted(inter)[:6]]))
print('')
print('从在跑的任务出发，8 层内可达函数共 %d 个' % len(reach))
inter = reach & POSTERS
if inter:
    print('与 posters 的交集 %d 个：%s' % (len(inter), ['0x%08X' % x for x in sorted(inter)[:12]]))
else:
    print('与 posters（31 个）的交集：**空** —— 在跑的任务根本走不到发事件的代码')
