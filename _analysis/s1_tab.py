# -*- coding: utf-8 -*-
"""s1_tab: dump the switch-id -> (group, mask) table used by CMatrixSwitchService."""
import struct, sys
IMG = "_analysis/p0_image.bin"; BASE = 0x02000000
data = open(IMG, "rb").read()
a = int(sys.argv[1], 0); n = int(sys.argv[2])
stride = int(sys.argv[3]) if len(sys.argv) > 3 else 8
for k in range(n):
    o = a - BASE + k * stride
    raw = data[o:o + stride]
    words = struct.unpack_from("<%dI" % (stride // 4), raw)
    print("idx %2d (0x%02X) @0x%08X: %s" % (k, k, a + k * stride,
          "  ".join("0x%08X" % x for x in words) + "   bytes=" + raw.hex()))