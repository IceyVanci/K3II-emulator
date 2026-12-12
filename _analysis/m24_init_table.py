# -*- coding: utf-8 -*-
"""读第二核 C 启动的**初始化表**（0x020D524C 起，每项 16 字节），看它是不是"把 ROM 拷进 ITCM"。"""
import struct, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
img = open("_analysis/p0_image.bin", "rb").read(); BASE = 0x02000000
TAB = 0x020D524C
print("表 0x%08X，共 10 项 x 16 字节：" % TAB)
for i in range(10):
    off = TAB - BASE + i * 16
    a, b, c, d = struct.unpack_from("<4I", img, off)
    print("  [%d] 0x%08X 0x%08X 0x%08X 0x%08X   -> src=0x%08X dst=0x%08X len=0x%X fn=0x%08X%s"
          % (i, a, b, c, d, a, b, c, d,
             "  <= 指向 ROM 里" if BASE <= a < BASE + len(img) else ""))
# 表头两个词（0x02021538/3C 提到的 pc 相对）
print()
print("0x02021538: 0x%08X" % struct.unpack_from("<I", img, 0x02021538 - BASE)[0])
print("0x0202153C: 0x%08X" % struct.unpack_from("<I", img, 0x0202153C - BASE)[0])
