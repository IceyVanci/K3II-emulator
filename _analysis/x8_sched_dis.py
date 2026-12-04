# -*- coding: utf-8 -*-
"""X-8：反汇编调度器核心 0x0213F000-0x0213F600 与状态设置点 0x02136400-0x02136800。"""
import sys, os
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
data = open(os.path.join(here, "p0_image.bin"), "rb").read()
BASE = 0x02000000
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
md.detail = False

def dump(lo, hi, label):
    print("=" * 70)
    print(label)
    print("=" * 70)
    off = lo - BASE
    for ins in md.disasm(data[off:off + (hi - lo)], lo):
        print("  0x%08X  %-8s %s" % (ins.address, ins.mnemonic, ins.op_str))

dump(0x0213F000, 0x0213F2A0, "调度器核心 A：0x0213F000-0x0213F2A0")
dump(0x0213F480, 0x0213F5C0, "调度器核心 B：0x0213F480-0x0213F5C0")
