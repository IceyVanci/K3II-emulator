# -*- coding: utf-8 -*-
"""R04 静态第 10 步：盯住「字存储最多」的几个函数，看是不是位图 blitter。
候选（按 str Rt,[Rn],#4 计数）：0x02E8FE94(56) 0x02712898(6) 0x0256380C(5)
                          0x0200B950(4) 0x020B23A0(4) 0x020E03F4(4) 0x02E97EC0(4)
只读镜像。
"""
import sys, os

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HERE = os.path.dirname(os.path.abspath(__file__))
IMG = os.path.join(HERE, "p0_image.bin")
BASE = 0x02000000
data = open(IMG, "rb").read()

from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)


def dis(start, n, label):
    print("")
    print("  --- %s @0x%08X (%d ins) ---" % (label, start, n))
    off = start - BASE
    for ins in md.disasm(data[off:off + n * 4], start):
        print("    %08X  %-8s %s" % (ins.address, ins.mnemonic, ins.op_str))


dis(0x02E8FE94, 56, "0x02E8FE94 (56 word-stores)")
dis(0x02712898, 56, "0x02712898 (6, UI module)")
dis(0x02E97EC0, 36, "0x02E97EC0 (4)")
