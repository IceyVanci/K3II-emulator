# -*- coding: utf-8 -*-
"""R-3：0x020B51D8（第二核的「使能三连」）是被谁调的？调完检查什么？"""
import sys, os, collections, bisect
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
data = open(os.path.join(here, "p0_image.bin"), "rb").read()
BASE = 0x02000000; N = len(data)
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
def sxt(v, b): return v - (1 << b) if v & (1 << (b-1)) else v
callers = collections.defaultdict(set)
for o in range(0, N-4, 4):
    w = int.from_bytes(data[o:o+4], "little")
    if (w & 0x0F000000) != 0x0B000000: continue
    site = BASE + o
    tgt = (site + 8 + (sxt(w & 0xFFFFFF, 24) << 2)) & 0xFFFFFFFF
    if BASE <= tgt < BASE + N: callers[tgt].add(site)
funcs = sorted(callers)
def encl(s):
    i = bisect.bisect_right(funcs, s) - 1
    return funcs[i] if i >= 0 else None
def dump(lo, hi, label):
    print("=" * 72); print(label); print("=" * 72)
    off = lo - BASE
    for ins in md.disasm(data[off:off+(hi-lo)], lo):
        print("   0x%08X  %-8s %s" % (ins.address, ins.mnemonic, ins.op_str))
T = 0x020B51D8
cur = {T}; seen = {T}
for depth in range(1, 5):
    print("-- 第 %d 层调用者 --" % depth)
    nxt = set()
    for g in sorted(cur):
        cs = sorted(callers.get(g, []))
        for s in cs:
            e = encl(s)
            print("     0x%08X <- 站点 0x%08X 属于函数 0x%08X" % (g, s, e if e else -1))
            if e and e not in seen: nxt.add(e); seen.add(e)
        if not cs: print("     0x%08X 无直接 bl 调用者（可能走函数指针）" % g)
    if not nxt: break
    cur = nxt
print()
f1 = sorted(callers.get(T, []))
if f1:
    e = encl(f1[0])
    dump(max(e, T - 0x200), T + 0x120, "调用者 0x%08X 之后跟着检查什么" % e)
