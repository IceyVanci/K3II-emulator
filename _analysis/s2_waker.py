# -*- coding: utf-8 -*-
"""S-2：稳态里那个真正在唤醒任务的路径是谁？"""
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
    print("=" * 74); print(label); print("=" * 74)
    off = lo - BASE
    for ins in md.disasm(data[off:off + (hi - lo)], lo):
        print("  0x%08X  %-8s %s" % (ins.address, ins.mnemonic, ins.op_str))
SITE = 0x0212CB88
f = encl(SITE)
print("站点 0x%08X 所属函数 = 0x%08X" % (SITE, f))
dump(f, f + 0xC0, "该函数开头")
print()
cur = {f}
seen = set(cur)
for depth in range(1, 6):
    nxt = set()
    print("-- 第 %d 层调用者 --" % depth)
    for g in sorted(cur):
        for s in sorted(callers.get(g, [])):
            e = encl(s)
            if e is None: continue
            print("    0x%08X <- 0x%08X (站点 0x%08X)" % (g, e, s))
            if e not in seen: nxt.add(e); seen.add(e)
    if not nxt: break
    cur = nxt
    if len(seen) > 200: print("    （过大，停止）"); break
