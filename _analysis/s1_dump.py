# -*- coding: utf-8 -*-
"""s1_dump: hex+word dump of a range with pointer classification, plus VT/typeinfo probe."""
import struct, sys, re
IMG = "_analysis/p0_image.bin"; BASE = 0x02000000
data = open(IMG, "rb").read(); N = len(data)
def u32(a):
    if a < BASE or a+4 > BASE+N: return None
    return struct.unpack_from("<I", data, a-BASE)[0]
def wdump(lo, hi, label=""):
    print("=== %s 0x%08X..0x%08X ===" % (label, lo, hi))
    a = lo
    while a < hi:
        w = u32(a) or 0
        tag = ""
        if BASE <= w < BASE+N:
            if 0x020D0000 <= w < 0x020D5300: tag = "  <- VTS/typeinfo area"
            else: tag = "  <- img"
        print("  0x%08X: %08X%s" % (a, w, tag))
        a += 4
if __name__ == "__main__":
    lo = int(sys.argv[1], 0); hi = int(sys.argv[2], 0)
    wdump(lo, hi)
