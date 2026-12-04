# -*- coding: utf-8 -*-
"""s1_regid: find who registers objects into the service registry (wrapper 0x02026AA4 / 0x02026B78)."""
import sys
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
IMG = "_analysis/p0_image.bin"; BASE = 0x02000000
data = open(IMG, "rb").read(); N = len(data)
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
sys.path.insert(0, ".")
W = {}
for k in range(N // 4):
    W[BASE + k * 4] = int.from_bytes(data[k*4:k*4+4], "little")
def callers(tgt):
    out = []
    for a, w in W.items():
        if (w & 0x0E000000) != 0x0A000000:
            continue
        o = w & 0x00FFFFFF
        if o & 0x00800000:
            o -= 0x01000000
        if a + 8 + (o << 2) == tgt:
            out.append(a)
    return out
for fn in (0x02026AA4, 0x02026B78):
    cs = callers(fn)
    print("wrapper 0x%08X : %d callers" % (fn, len(cs)))
    for a in cs:
        lo = a - 0x20
        txt = []
        for i in md.disasm(data[lo-BASE:a-BASE], lo):
            txt.append("%s %s" % (i.mnemonic, i.op_str))
        print("   0x%08X  <- %s" % (a, " | ".join(txt[-5:])))