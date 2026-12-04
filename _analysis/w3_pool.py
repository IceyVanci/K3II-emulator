# -*- coding: utf-8 -*-
"""W-3：线程池管理器（0x0212C71C ← 0x02128194 ← 0x02A2DC04）的调用现场，
      以及同一个应用层模块里有没有「投递工作项」的函数。"""
import sys, os, collections, bisect
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
data = open(os.path.join(here, "p0_image.bin"), "rb").read()
BASE = 0x02000000; N = len(data)
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
def dump(lo, hi, label):
    print("=" * 74); print(label); print("=" * 74)
    off = lo - BASE
    for ins in md.disasm(data[off:off+(hi-lo)], lo):
        print("   0x%08X  %-8s %s" % (ins.address, ins.mnemonic, ins.op_str))
dump(0x02A311E0, 0x02A31280, "应用层调用点 0x02A31220 附近")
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
print()
print("== 0x0212C71C 的所有调用点（含上一层）==")
for s in sorted(callers.get(0x0212C71C, [])):
    print("   站点 0x%08X 属于 0x%08X" % (s, encl(s) or -1))
print()
print("== 0x02128194 的调用点 ==")
for s in sorted(callers.get(0x02128194, [])):
    print("   站点 0x%08X 属于 0x%08X" % (s, encl(s) or -1))
print()
print("== 0x02A2DC04 被谁调 ==")
for s in sorted(callers.get(0x02A2DC04, [])):
    print("   站点 0x%08X 属于 0x%08X" % (s, encl(s) or -1))
