# -*- coding: utf-8 -*-
# P1：0x024B72C4 / 0x024B73C0 是显示 API 的包装层。谁调它们？
#      同时检查：66 个任务类的 vtable 项里有没有落在这两个函数（或它们的调用者）上。
import sys, os, bisect, collections, json
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
data = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
BASE = 0x02000000; N = len(data)
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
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
API = [0x024B72C4, 0x024B73C0]
for t in API:
    cs = sorted(callers.get(t, []))
    print('== 0x%08X 被 %d 处调用 ==' % (t, len(cs)))
    for c in cs[:10]:
        print('   站点 0x%08X 属于 0x%08X' % (c, encl(c) or -1))
    print('')
# 谁（两层内）能到 API
reach = set()
for a in API:
    for c in callers.get(a, []):
        f = encl(c)
        if f: reach.add(f)
reach1 = set(reach)
for f in list(reach1):
    for c in callers.get(f, []):
        e = encl(c)
        if e: reach.add(e)
print('两层内能到显示 API 的函数共 %d 个（一层 %d 个）' % (len(reach), len(reach1)))
print('   一层:', ['0x%08X' % x for x in sorted(reach1)[:12]])
print('')
rows = json.load(open(os.path.join(here, 'task_classes.json'), encoding='utf-8'))
hit = []
for r in rows:
    ents = [int(x, 16) for x in r['entries']]
    for e in ents:
        if e in reach or e in reach1 or e in API:
            hit.append((r['cls'], r['vtable'], r['slots'], '0x%08X' % e))
print('== 66 个类里，vtable 项落在“显示 API 可达集”里的 ==')
if not hit: print('   （没有）')
for h in hit: print('   %s vtable=%s 槽%s -> %s' % h)
