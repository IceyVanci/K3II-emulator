# -*- coding: utf-8 -*-
"""C-8：0xCB000000 是什么？A9 侧知不知道它？"""
import sys, os, struct, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
data = open(os.path.join(here, "p0_image.bin"), "rb").read()
BASE = 0x02000000
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
print("== 镜像里 0xCB0xxxxx 区间的字面量 ==")
found = collections.Counter()
for off in range(0, len(data) - 4, 4):
    v = int.from_bytes(data[off:off+4], "little")
    if 0xCB000000 <= v < 0xCC000000:
        found[v] += 1
for v, n in sorted(found.items())[:40]:
    print("   0x%08X  %d 次" % (v, n))
print("   合计 %d 个不同值，%d 处" % (len(found), sum(found.values())))
print()
print("== C-Core 出错点附近 0x020B5190-0x020B5230 ==")
off = 0x020B5190 - BASE
for ins in md.disasm(data[off:off+0xA0], 0x020B5190):
    print("   0x%08X  %-8s %s" % (ins.address, ins.mnemonic, ins.op_str))
