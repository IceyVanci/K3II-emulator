# -*- coding: utf-8 -*-
"""s1b_pres: probe the presentation object vtable 0x02A730F8 / identify typeinfo."""
import struct, re, sys
IMG = "_analysis/p0_image.bin"; BASE = 0x02000000
data = open(IMG, "rb").read(); N = len(data)
def u32(a):
    if a < BASE or a + 4 > BASE + N:
        return None
    return struct.unpack_from("<I", data, a - BASE)[0]
def wrefs(val):
    out = []
    pat = struct.pack("<I", val)
    i = data.find(pat)
    while i >= 0:
        out.append(BASE + i + (0 if i % 4 == 0 else 0))
        i = data.find(pat, i + 1)
    return out

print("=== words 0x02A730C0 .. 0x02A73160 ===")
a = 0x02A730C0
while a < 0x02A73160:
    print("  0x%08X: %08X" % (a, u32(a) or 0))
    a += 4
print()
for off in (0x02A730E0, 0x02A730E8, 0x02A730F0, 0x02A730F4):
    v = u32(off)
    print("u32(0x%08X) = 0x%08X" % (off, v or 0))
print()
print("value 0x02A730F8 appears at:", ["0x%08X" % x for x in wrefs(0x02A730F8)])
print("value 0x02A73120 appears at:", ["0x%08X" % x for x in wrefs(0x02A73120)])
print("value 0x02714BDC appears at:", ["0x%08X" % x for x in wrefs(0x02714BDC)])
print("value 0x02714C1C appears at:", ["0x%08X" % x for x in wrefs(0x02714C1C)])
print("value 0x02714DB0 appears at:", ["0x%08X" % x for x in wrefs(0x02714DB0)])
print("value 0x02714B24 appears at:", ["0x%08X" % x for x in wrefs(0x02714B24)])