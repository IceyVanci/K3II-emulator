# -*- coding: utf-8 -*-
import os, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
img = open(os.path.join(HERE, "p0_image.bin"), "rb").read()
BASE = 0x02000000
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM, CS_MODE_THUMB
def hexdump(addr, n=64):
    off = addr - BASE
    b = img[off:off+n]
    print("hex 0x%08X (off 0x%X):" % (addr, off))
    for i in range(0, len(b), 16):
        print("  %08X  %s" % (addr+i, " ".join("%02X" % x for x in b[i:i+16])))
def dis_sk(addr, n=24, mode=CS_MODE_ARM):
    md = Cs(CS_ARCH_ARM, mode); md.skipdata = True
    off = addr - BASE
    print("dis 0x%08X mode=%s：" % (addr, "ARM" if mode == CS_MODE_ARM else "THUMB"))
    cnt = 0
    for ins in md.disasm(img[off:off+n*4], addr):
        print("  0x%08X  %-8s %s" % (ins.address, ins.mnemonic, ins.op_str))
        cnt += 1
        if cnt >= n: break
hexdump(0x02008530, 80)
print()
dis_sk(0x02008540, 12)
dis_sk(0x02008540, 12, CS_MODE_THUMB)
hexdump(0x02008560, 32)
