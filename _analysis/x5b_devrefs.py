# -*- coding: utf-8 -*-
"""X-5b：改进版 —— 只看「像寄存器地址」的字面量（4 字节对齐、非 ASCII 文本）。"""
import sys, os, json, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
data = open(os.path.join(here, "p0_image.bin"), "rb").read()
BASE = 0x02000000

TARGETS = [("DPU", 0x20800000, 0x20830000), ("DISP0", 0x20000000, 0x20030000),
           ("DISP1", 0x20030000, 0x20040000), ("FB", 0x20A00000, 0x20D00000),
           ("BLK205", 0x20500000, 0x20580000)]

def ascii_word(v):
    return all(0x20 <= b <= 0x7E for b in v.to_bytes(4, "little"))

def prev_func(addr):
    a = addr - 4
    while a >= max(BASE, addr - 0x1000):
        off = a - BASE
        if 0 <= off <= len(data) - 4:
            w = int.from_bytes(data[off:off + 4], "little")
            if (w & 0xFFFF0000) == 0xE92D0000 and (w & 0x4000):
                return a
            if (w & 0x0FFF0000) == 0x092D0000 and (w & 0x4000):
                return a
        a -= 4
    return None

for tag, lo, hi in TARGETS:
    hits = []
    for off in range(0, len(data) - 4, 4):
        v = int.from_bytes(data[off:off + 4], "little")
        if not (lo <= v < hi):
            continue
        if v & 3:
            continue
        if ascii_word(v):
            continue
        hits.append((BASE + off, v))
    print("== %s 区间 0x%08X..0x%08X : %d 处可疑字面量 ==" % (tag, lo, hi, len(hits)))
    byfunc = collections.defaultdict(list)
    orphan = []
    for a, v in hits:
        f = prev_func(a)
        if f is None: orphan.append((a, v))
        else: byfunc[f].append((a, v))
    for f in sorted(byfunc):
        vs = byfunc[f]
        print("   函数 0x%08X : %d 处" % (f, len(vs)))
        for a, v in vs[:14]:
            print("        池 0x%08X -> 0x%08X" % (a, v))
    print("   无法归函数 %d 处: %s" % (len(orphan), ["0x%08X:0x%08X" % (a, v) for a, v in orphan[:10]]))
    print()
