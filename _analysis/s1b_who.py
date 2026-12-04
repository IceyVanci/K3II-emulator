# -*- coding: utf-8 -*-
"""s1b_who: static refs for the presentation class ctor/loop + neighbours."""
import struct, sys
IMG = "_analysis/p0_image.bin"; BASE = 0x02000000
data = open(IMG, "rb").read(); N = len(data)
def wrefs(val):
    out = []; pat = struct.pack("<I", val); i = data.find(pat)
    while i >= 0:
        out.append(BASE + i); i = data.find(pat, i + 1)
    return out
def blcallers(tgt):
    out = []
    for k in range(N // 4):
        w = int.from_bytes(data[k*4:k*4+4], "little")
        if (w & 0x0E000000) != 0x0A000000:
            continue
        a = BASE + k * 4
        o = w & 0x00FFFFFF
        if o & 0x00800000:
            o -= 0x01000000
        if a + 8 + (o << 2) == tgt:
            out.append(a)
    return out
targets = [0x02714B74, 0x02714B24, 0x02714DB0, 0x02714C5C, 0x02714D8C, 0x02714E1C,
           0x02712844, 0x0270C034, 0x0270C384, 0x0270C3CC, 0x0270C3E8, 0x0270C408,
           0x02794750, 0x027B2D90, 0x0281D328, 0x0279554C, 0x02795594, 0x024B70D4,
           0x024F3C20, 0x02702B94]
for t in targets:
    ws = wrefs(t)
    bs = blcallers(t)
    print("0x%08X  literals=%d %s" % (t, len(ws), ["0x%08X" % x for x in ws[:10]]))
    print("            bl-callers=%d %s" % (len(bs), ["0x%08X" % x for x in bs[:10]]))