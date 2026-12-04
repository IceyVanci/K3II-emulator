# -*- coding: utf-8 -*-
"""s1_offbl: image-wide, instruction-accurate scan for BL targets outside the image."""
import collections, sys
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
from capstone.arm import ARM_INS_BL, ARM_INS_BLX, ARM_OP_IMM
from capstone import CS_GRP_CALL
IMG = "_analysis/p0_image.bin"; BASE = 0x02000000
data = open(IMG, "rb").read(); N = len(data)
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
md.skipdata = True
md.detail = True
pages = collections.Counter()
sites = []
n = 0
for ins in md.disasm(data, BASE):
    n += 1
    if ins.id not in (ARM_INS_BL, ARM_INS_BLX):
        continue
    if not ins.operands or ins.operands[0].type != ARM_OP_IMM:
        continue
    t = ins.operands[0].imm
    if BASE <= t < BASE + N:
        continue
    pages[t & 0xFFF00000] += 1
    sites.append((ins.address, t))
print("decoded instructions:", n)
print("off-image BL sites: %d" % len(sites))
for p, c in pages.most_common(20):
    print("   target page 0x%08X : %d" % (p, c))
print("--- sites in 0x01000000 page ---")
for a, t in sites:
    if 0x01000000 <= t < 0x01100000:
        print("   0x%08X -> 0x%08X" % (a, t))