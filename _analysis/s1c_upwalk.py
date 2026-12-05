# -*- coding: utf-8 -*-
# S1-c：从「发事件的上层函数」一路往上追调用者，直到撞上某个任务类的 run 方法。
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
taskrun = {}
for r in rows:
    for k in (r['run_raw'], r['run']):
        taskrun[int(k, 16)] = (r['cls'], r['slots'])
    for e in r['entries']:
        taskrun[int(e, 16)] = (r['cls'], r['slots'])
SEEDS = [0x0214CCF0, 0x0214CC60, 0x02150270, 0x02150398, 0x0214FFB0, 0x0214FB80, 0x0214FD10]
print('从发事件的上层函数往上追（最多 6 层）：')
for seed in SEEDS:
    print('')
    print('== 种子 0x%08X ==' % seed)
    seen = {seed}
    cur = {seed}
    for depth in range(1, 7):
        nxt = set()
        for f in sorted(cur):
            for c in sorted(callers.get(f, [])):
                e = encl(c)
                if e is None or e in seen: continue
                seen.add(e); nxt.add(e)
                tag = ''
                if e in taskrun:
                    tag = '   <<<<< 任务类 %s 的 run/vtable（槽 %s）' % taskrun[e]
                print('   %d 层: 0x%08X <- 0x%08X%s' % (depth, f, e, tag))
        if not nxt:
            print('   %d 层: 无更多静态调用者' % depth)
            break
        cur = nxt
