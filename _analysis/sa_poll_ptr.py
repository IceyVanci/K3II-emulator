# -*- coding: utf-8 -*-
"""Literal-pointer census for the poll/handle API family."""
import struct
BASE = 0x02000000
img = open("_analysis/p0_image.bin", "rb").read()
N = len(img)

def find_word(v, aligned=True):
    b = struct.pack("<I", v)
    out = []
    i = img.find(b)
    while i >= 0:
        if (not aligned) or (i % 4 == 0):
            out.append(BASE + i)
        i = img.find(b, i + 1)
    return out

def look(a, before=8, after=8):
    """print a window of words around a, marking code pointers"""
    print("   --- window around %08X ---" % a)
    for k in range(-before, after + 1):
        p = a + 4 * k
        o = p - BASE
        if o < 0 or o > N - 4: continue
        w = int.from_bytes(img[o:o+4], "little")
        mark = ""
        if 0x02000000 <= w < BASE + N:
            mark = "  <- code ptr" if (w & 1) == 0 else "  <- thumb ptr"
        tag = " <<<" if k == 0 else ""
        print("     %08X: %08X%s%s" % (p, w, tag, mark))

TARGETS = {
    0x02703F98: "submit/handle-issue (push r4-r7,lr)",
    0x02704028: "thunk: b 0x02703F98 with r1=0",
    0x02704038: "cancel: b gate(0x230823C) with r1=-1",
    0x02704044: "test: gate(0x2308264)==0",
    0x02703B3C: "pin set/clear reg1",
    0x02703BA4: "pin orr reg1 (0x02703BB0 body)",
    0x02703C6C: "pin orr reg2 (0x02703C78 body)",
    0x02703C98: "pin tst reg2",
    0x02703D08: "pin bic reg3 (0x02703D14 body)",
    0x02703A34: "pin-object ctor (vtable 0x02A58B3C)",
    0x02A58B3C: "vtable used by 0x02703A34",
}

for t, why in TARGETS.items():
    hits = find_word(t)
    print()
    print("== %08X  %s" % (t, why))
    print("   literal refs (%d): %s" % (len(hits), [("%08X" % h) for h in hits[:24]]))
    for h in hits[:4]:
        look(h, 6, 8)
