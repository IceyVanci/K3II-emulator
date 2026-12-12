# -*- coding: utf-8 -*-
"""有没有代码把字面量指向 0x00100000-0x001027FF（那 10 KB 缺口）？"""
import struct, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
img = open("_analysis/p0_image.bin", "rb").read(); BASE = 0x02000000
LO, HI = 0x00100000, 0x00102800
vals = {}
for off in range(0, len(img) - 3, 4):
    v = struct.unpack_from("<I", img, off)[0]
    if LO <= v < HI:
        vals.setdefault(v, []).append(BASE + off)
print("字面量落在 0x00100000-0x001027FF 的不同值：%d" % len(vals))
for v in sorted(vals)[:20]:
    print("   0x%08X  %d 处  首 %s" % (v, len(vals[v]), [hex(a) for a in vals[v][:3]]))
# 也看看"可能是起始地址"的 0x00100000 本身
print()
print("0x00100000 出现 %d 次；0x001027F4 出现 %d 次" %
      (len(vals.get(0x00100000, [])), len(vals.get(0x001027F4, []))))
