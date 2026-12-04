
import sys, struct, re
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000; SIZE = len(img)
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
def w(a):
    if a < BASE or a+4 > BASE+SIZE: return None
    return struct.unpack_from("<I", img, a-BASE)[0]
def dec_movwt(ww):
    # returns (kind, rd, imm16) or None
    if (ww & 0x0FF00000) == 0x03000000: kind="movw"
    elif (ww & 0x0FF00000) == 0x03400000: kind="movt"
    else: return None
    rd = (ww>>12)&0xF
    imm4 = (ww>>16)&0xF
    imm12 = ww & 0xFFF
    return (kind, rd, (imm4<<12)|imm12)
res = {}
n=len(img)//4
for k in range(n):
    ww = struct.unpack_from("<I", img, k*4)[0]
    d = dec_movwt(ww)
    if d: res[BASE+k*4] = d
print("movw/movt count: %d" % len(res))
# pair: for each movt, look back up to 24 insns for movw on same reg
keys = sorted(res)
out=[]
for a in keys:
    kind, rd, imm16 = res[a]
    if kind != "movt": continue
    for b in range(a-4, a-4*24, -4):
        d = res.get(b)
        if not d: continue
        k2, rd2, hi2 = d
        if rd2 == rd:
            if k2 == "movw":
                val = (imm16<<16) | hi2
                out.append((a, b, rd, val))
            break
print("pairs: %d" % len(out))
import collections
def cls(v):
    if 0xC0000000 <= v < 0xD0000000: return "PERIPH"
    if 0x02000000 <= v < 0x03000000: return "IMAGE"
    if 0x00000000 <= v < 0x02000000: return "LOW"
    return "OTHER"
per = [x for x in out if cls(x[3])=="PERIPH"]
print()
print("== peripheral constants built with movw/movt (n=%d) ==" % len(per))
seen=collections.Counter()
for a,b,rd,val in per:
    seen[(val & 0xFFFFF000, val)] += 1
for (_,val),c in sorted(seen.items()):
    sites = [ "%08X" % a for a,b,rd,val2 in per if val2==val ]
    print("  %08X  x%-3d  at %s" % (val, c, " ".join(sites[:8])))
