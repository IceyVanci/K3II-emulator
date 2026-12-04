# -*- coding: utf-8 -*-
import sys, os, collections, bisect
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
data = open(os.path.join(here, "p0_image.bin"), "rb").read()
BASE = 0x02000000; N = len(data)
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM, CS_MODE_THUMB
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
mt = Cs(CS_ARCH_ARM, CS_MODE_THUMB)
def dump(lo, hi, label, thumb=False):
    print("=" * 72); print(label); print("=" * 72)
    off = lo - BASE
    engine = mt if thumb else md
    n = 0
    for ins in engine.disasm(data[off:off + (hi - lo)], lo):
        print("  0x%08X  %-8s %s" % (ins.address, ins.mnemonic, ins.op_str)); n += 1
    if n == 0: print("   （无法反汇编）")
dump(0x0212A300, 0x0212A600, "C. 活跃的对象表写者 0x0212A300-0x0212A600")
dump(0x0212A900, 0x0212AA00, "D. 0x0212A900-0x0212AA00")
dump(0x02136500, 0x02136740, "B(thumb). 0x02136500-0x02136740", thumb=True)

def sxt(v, b): return v - (1 << b) if v & (1 << (b - 1)) else v
callers = collections.defaultdict(set)
for off in range(0, N - 4, 4):
    w = int.from_bytes(data[off:off+4], "little")
    if (w & 0x0F000000) != 0x0B000000: continue
    site = BASE + off
    tgt = (site + 8 + (sxt(w & 0xFFFFFF, 24) << 2)) & 0xFFFFFFFF
    if BASE <= tgt < BASE + N: callers[tgt].add(site)
funcs = sorted(callers)
def encl(s):
    i = bisect.bisect_right(funcs, s) - 1
    return funcs[i] if i >= 0 else None
ROOTS = [0x0212A3C0, 0x0212A544, 0x0212A9AC, 0x0213F3D8, 0x0213F2F8, 0x0213F190,
         0x0213F200, 0x0213F270, 0x0213F068, 0x0213F000, 0x0213F0C8, 0x0213F138,
         0x021365E0, 0x021366E8, 0x02139BBC, 0x02139C70, 0x02139D88]
print()
print("=" * 72)
print("E. 这些原语的调用者")
print("=" * 72)
for r in ROOTS:
    cs = sorted(callers.get(r, []))
    print("  0x%08X : %d 个站点" % (r, len(cs)))
    seen = []
    for c in cs:
        e = encl(c)
        seen.append("0x%08X@0x%08X" % (e, c))
    print("      " + "  ".join(seen[:14]))
