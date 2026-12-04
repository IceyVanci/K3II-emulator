
import sys, struct, re
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
def dis(start, n, label=""):
    print("--- %s %08X ---" % (label, start))
    out=[]
    for i in md.disasm(img[start-BASE: start-BASE+n*4], start):
        out.append("  %08X  %-8s %-8s %s" % (i.address, i.bytes.hex(), i.mnemonic, i.op_str))
        if len(out)>=n: break
    print("\n".join(out)); print()

def sx24(v):
    return v-0x1000000 if v & 0x800000 else v

def scan_branches():
    br = {}
    n = len(img)//4
    for k in range(n):
        w = struct.unpack_from("<I", img, k*4)[0]
        op = (w >> 24) & 0xFF
        if (op & 0x0F) == 0x0A or (op & 0x0F) == 0x0B:   # B / BL
            pc = BASE + k*4
            tgt = (pc + 8 + (sx24(w & 0xFFFFFF) << 2)) & 0xFFFFFFFF
            br.setdefault(tgt, []).append(pc)
    return br
BR = scan_branches()
def callers(a):
    return BR.get(a, [])

dis(0x0256FB40, 24, "setter 0x0256FB7C and neighbours")
for t in (0x0256FB7C, 0x0256FBD4, 0x0256D99C, 0x0256FBC8, 0x0256FBE4, 0x0256FBF4, 0x0256FBB0, 0x0256FB94):
    c = callers(t)
    print("callers of %08X (n=%d): %s" % (t, len(c), " ".join("%08X"%x for x in c[:30])))
print()
dis(0x02570A30, 30, "touch site")
