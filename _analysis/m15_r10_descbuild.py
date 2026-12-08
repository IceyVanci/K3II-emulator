
# -*- coding: utf-8 -*-
"""m15_r10_descbuild —— 谁造 layer_upload 的描述块？看 0x024F3AD8 与 0x024F48EC 两处。"""
import sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read(); BASE=0x02000000
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
def dis(a1,a2,label):
    print("=== %s 0x%08X..0x%08X ===" % (label,a1,a2))
    for i in md.disasm(bytes(IMG[a1-BASE:a2-BASE]), a1):
        mark=""
        if i.mnemonic=="bl":
            mark="   <<<"
        print("  0x%08X  %-8s %s%s" % (i.address,i.mnemonic,i.op_str,mark))
    print()
dis(0x024F3A90, 0x024F3AE8, "调用点 A 附近")
dis(0x024F48A0, 0x024F4900, "调用点 B 附近")
