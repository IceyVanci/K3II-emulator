# -*- coding: utf-8 -*-
"""X-20：反汇编 event_set 的 5 个上层包装 —— 它们会带「对象句柄 + 事件位」常量，
        这两个常量直接告诉我们「谁给哪个任务发什么事件」。"""
import sys, os
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
data = open(os.path.join(here, "p0_image.bin"), "rb").read()
BASE = 0x02000000
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
def dump(lo, hi, label):
    print("=" * 74); print(label); print("=" * 74)
    off = lo - BASE
    for ins in md.disasm(data[off:off + (hi - lo)], lo):
        print("  0x%08X  %-8s %s" % (ins.address, ins.mnemonic, ins.op_str))
dump(0x0214D2B0, 0x0214D330, "L1. 包装1 0x0214D2D8（在 0x0214D30C 调 event_set）")
dump(0x0214E020, 0x0214E0B0, "L2. 包装2 0x0214E030（在 0x0214E098 调 event_set）")
dump(0x02150F18, 0x02151030, "L3. 包装3/4/5 0x02150F60 / 0x02150F78 / 0x02150FF0")
