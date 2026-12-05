# -*- coding: utf-8 -*-
# P6：0x02795594 / 0x02795764（显示 API 的两个调用者）往上是谁？
import sys, os, bisect, collections, json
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
rows = json.load(open(os.path.join(here, 'task_classes.json'), encoding='utf-8'))
runset = {}
for r in rows:
    for e in r['entries']:
        runset[int(e, 16)] = (r['cls'], r['slots'])
    for e in (r['run_raw'], r['run']):
        runset[int(e, 16)] = (r['cls'], r['slots'])
def chain(a, depth=3):
    cur = {a}; seen = {a}
    for d in range(1, depth + 1):
        nxt = set()
        for f in sorted(cur):
            cs = sorted(callers.get(f, []))
            for c in cs:
                e = encl(c)
                if e is None or e in seen: continue
                seen.add(e); nxt.add(e)
                tag = ''
                if e in runset: tag = '  <<< 这是任务类 %s 的 vtable 项/run（槽 %s）' % runset[e]
                print('   %d 层: 0x%08X <- 站点 0x%08X 属于 0x%08X%s' % (d, f, c, e, tag))
        if not nxt:
            print('   %d 层: 没有再上层的静态调用者（可能经函数指针/虚调用）' % d)
            break
        cur = nxt
for a in (0x02795594, 0x02795764):
    print('== 0x%08X 的调用链 ==' % a)
    chain(a)
    print('')
