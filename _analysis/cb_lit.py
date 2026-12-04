# -*- coding: utf-8 -*-
import sys, os
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
data = open(os.path.join(here, "p0_image.bin"), "rb").read()
BASE = 0x02000000
def rd(a):
    return int.from_bytes(data[a-BASE:a-BASE+4], "little")
print("== 0x020B51D8 那个「使能序列」用到的寄存器字面量 ==")
for lit, note in ((0x020B52DC, "第 1 个（实测首访 = 0xCB000000）"),
                  (0x020B52E0, "第 2 个"), (0x020B52E4, "第 3 个"),
                  (0x020B52E8, "第 4 个?"), (0x020B52EC, "第 5 个?")):
    print("   0x%08X -> 0x%08X   %s" % (lit, rd(lit), note))
print()
print("== 该函数之后那几个也引用同一批字面量的函数 ==")
for a in (0x020B5238, 0x020B525C):
    print("   0x%08X: 用到 0x%08X / 0x%08X" % (a, rd(a+8+0xA8) if a == 0x020B5238 else 0,
          rd(0x020B5244+8+0xA0) if False else 0))
print("   0x020B5238: ldr r0,[pc,#0xa8] -> 0x%08X ; ldr r1,[pc,#0xa0] -> 0x%08X"
      % (rd(0x020B5238+8+0xA8), rd(0x020B5244+8+0xA0)))
print("   0x020B525C: ldr r1,[pc,#0x84] -> 0x%08X" % rd(0x020B525C+8+0x84))
