
import struct
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
BASE = 0x02000000
img = open("_analysis/p0_image.bin","rb").read()
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
def IW(a):
    o = a - BASE
    return struct.unpack_from("<I", img, o)[0] if 0 <= o and o+4 <= len(img) else None
def nm(a):
    o = a - BASE
    if not (0 <= o < len(img)): return None
    e = img.find(b"\0", o)
    if e < 0 or e - o > 90: return None
    s = img[o:e]
    if len(s) < 4 or any(c < 32 or c > 126 for c in s): return None
    return s.decode("ascii")

def dis(lo, hi, label):
    print("=== %s  0x%08X..0x%08X ===" % (label, lo, hi))
    off = lo - BASE
    for i in md.disasm(img[off:off+(hi-lo)], lo):
        print("  %08X  %-8s %s" % (i.address, i.mnemonic, i.op_str))
    print()

dis(0x02703E00, 0x02703FA0, "after the per-bank accessors (list link?)")

# for a call site: scan backwards for ldr rX,[pc,#imm] and resolve string
import re
def ctx_strings(site, back=0x120):
    out = []
    lo = site - back
    if lo < BASE: lo = BASE
    off = lo - BASE
    for i in md.disasm(img[off:off+(site-lo)+4], lo):
        if i.mnemonic == "ldr" and "[pc," in i.op_str:
            try:
                imm = int(i.op_str.split("#")[-1].rstrip("]"), 0)
            except Exception:
                continue
            pc = i.address + 8
            tgt = pc + imm
            v = IW(tgt)
            if v and 0x02000000 <= v < 0x0300F000:
                s = nm(v)
                if s: out.append((i.address, tgt, v, s))
    return out

print("=== strings visible near pin-op call sites ===")
for site in (0x02518FCC, 0x0254C1A0, 0x0254C31C, 0x0255575C, 0x0259FA68, 0x025CA5D0,
             0x02841D24, 0x028645EC, 0x02864A84, 0x0251CB30):
    ss = ctx_strings(site)
    print("  site 0x%08X:" % site)
    if not ss:
        print("       (no strings)")
    for a, pool, v, s in ss[:4]:
        print("       %08X ldr pool %08X -> %08X \"%s\"" % (a, pool, v, s))
