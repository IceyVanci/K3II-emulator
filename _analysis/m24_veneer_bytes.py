# -*- coding: utf-8 -*-
import struct, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
img = open("_analysis/p0_image.bin", "rb").read(); BASE = 0x02000000
for addr in (0x020E7C08, 0x020E7C08 + 0x100):
    off = addr - BASE
    raw = img[off:off+32]
    print("0x%08X: %s" % (addr, " ".join("%02X" % b for b in raw)))
    print("   as words: %s" % ["0x%08X" % w for w in struct.unpack("<8I", raw)])
