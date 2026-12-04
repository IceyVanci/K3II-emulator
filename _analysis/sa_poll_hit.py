# -*- coding: utf-8 -*-
import struct
BASE = 0x02000000
img = open("_analysis/p0_image.bin", "rb").read()
N = len(img)
BIT = open("_analysis/p5_bitmap.bin", "rb").read()
def ex(a):
    i = (a - BASE) >> 2
    if i < 0 or i >= len(BIT)*8: return None
    return bool(BIT[i>>3] & (1<<(i&7)))

probe = [0x02703F98,0x02703F9C,0x02703FA0,0x02703FE0,0x02703FF0,0x02704000,0x02704004,
         0x02704020,0x02704028,0x02704034,0x02704038,0x02704040,0x02704044,0x02704048,
         0x0270404C,0x02704050,0x02704060,0x02703B3C,0x02703BA4,0x02703BB0,0x02703C6C,
         0x02703C78,0x02703C98,0x02703D08,0x02703D14,0x02703A34,0x0230821C,0x0230823C,
         0x02308264,0x02308284,0x02544CB4,0x02712D08,0x02712844,0x0252C080,0x0252C090]
print("== executed? (p5_bitmap from the 3.54M-insn run) ==")
for a in probe:
    print("   %08X exec=%s" % (a, ex(a)))

print()
print("== any pointer into 02703A00..02704100 (4-byte aligned) ==")
lo, hi = 0x02703A00, 0x02704100
hits = []
for o in range(0, N-4, 4):
    w = int.from_bytes(img[o:o+4], "little")
    if lo <= w < hi:
        hits.append((BASE+o, w))
print("   count:", len(hits))
for a,w in hits[:60]:
    print("   %08X -> %08X" % (a,w))
