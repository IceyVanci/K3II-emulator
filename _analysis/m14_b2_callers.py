
# -*- coding: utf-8 -*-
"""m14_b2_callers：看 draw_string 的 4 个调用点各自在什么上下文里（谁在合成页面）。"""
import sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import *
IMG = open(r"_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)

CALLERS = [0x025C97BC, 0x0269F4DC, 0x0283EE6C, 0x02862900]

def enclosing(a, back=0x400):
    # 找最近的 push {...,lr} 且其后无 pop pc
    cand = None
    for off in range(0, back, 4):
        addr = a - off
        w = struct.unpack_from("<I", IMG, addr-BASE)[0]
        if (w & 0xFFFF4000) == 0xE92D4000:
            cand = addr
    return cand

for c in CALLERS:
    s = enclosing(c)
    print("=== 调用点 0x%08X  所在函数起点≈0x%08X ===" % (c, s if s else 0))
    lo = (s if s else c-0x80)
    for i in md.disasm(bytes(IMG[lo-BASE:c-BASE+8]), lo):
        mark = "  <<< draw_string" if i.address == c else ""
        print("  0x%08X  %-8s %s%s" % (i.address, i.mnemonic, i.op_str, mark))
    print()
