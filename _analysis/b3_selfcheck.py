# -*- coding: utf-8 -*-
# B3：先自检调用图机器对不对 —— 用已知成立的一条链验证：
#   槽 67 run 0x0275307C -> 0x02752FA4（实测过）；再往下到 0x024B73C0（上传 API，实测进入过）。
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
callees = collections.defaultdict(set)
for o in range(0, N-4, 4):
    w = int.from_bytes(data[o:o+4], 'little')
    if (w & 0x0F000000) != 0x0B000000: continue
    site = BASE + o
    tgt = (site + 8 + (sxt(w & 0xFFFFFF, 24) << 2)) & 0xFFFFFFFF
    if BASE <= tgt < BASE + N:
        f = encl(site)
        if f: callees[f].add(tgt)
print('自检 1：encl(0x027530D0) = 0x%08X（期望 0x0275307C 或附近的合法函数头）' % (encl(0x027530D0) or 0))
print('自检 2：callees[0x0275307C] 是否含 0x02752FA4 ？ %s' % (0x02752FA4 in callees.get(0x0275307C, set())))
print('        callees[0x0275307C] = %s' % ['0x%08X' % x for x in sorted(callees.get(0x0275307C, set()))[:10]])
print('自检 3：callees 里 0x0275307C 这个键存在吗？ %s' % (0x0275307C in callees))
print('        这个键的兄弟（同函数）: encl(0x0275307C)=0x%08X' % (encl(0x0275307C) or 0))
# 从 0x0275307C 向下 BFS，看能不能到 0x024B73C0
for start, label in ((0x0275307C, 'run 原值'), (encl(0x0275307C) or 0x0275307C, 'encl 归并后')):
    seen = {start}; frontier = {start}; found = None
    for d in range(1, 9):
        nxt = set()
        for f in frontier:
            for g in callees.get(f, ()):
                if g in seen: continue
                seen.add(g); nxt.add(g)
                if g == 0x024B73C0 and found is None: found = d
        if found: break
        frontier = nxt
        if not frontier: break
    print('从 %s（0x%08X）向下：可达 %d 个函数，到达 0x024B73C0 = %s'
          % (label, start, len(seen), ('%d 层' % found) if found else '否'))
