# -*- coding: utf-8 -*-
"""M24 反汇编窗口（只读镜像）。"""
import os, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM

HERE = os.path.dirname(os.path.abspath(__file__))
IMG = os.path.join(HERE, "p0_image.bin")
BASE = 0x02000000
data = open(IMG, "rb").read()
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
md.detail = False

def dis(lo, hi, title):
    print("### %s  0x%08X..0x%08X" % (title, lo, hi))
    off = lo - BASE
    blob = data[off:off + (hi - lo)]
    for i in md.disasm(blob, lo):
        tag = ""
        print("  0x%08X  %08x  %-8s %s" % (i.address, i.bytes.hex() and int.from_bytes(i.bytes[:4], "little") if len(i.bytes) == 4 else 0, i.mnemonic, i.op_str))
    print()

dis(0x02000200, 0x02000460, "复位入口 + MIDR 判定 + 非A9 自旋 + 跳转")
dis(0x02020100, 0x02020310, "第二核入口 0x02020100")
dis(0x02020FE0, 0x02021030, "16 KiB 拷贝循环")
dis(0x020214E0, 0x02021530, "拷贝后 0x020214FC")
