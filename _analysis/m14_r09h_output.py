
# -*- coding: utf-8 -*-
"""m14_r09h —— 0x027DAF00 那段统计输出到底写给谁：看 0x27073EC 与 0x273D6D0。"""
import sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read(); BASE=0x02000000
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
def dis(a1,a2,label):
    print("=== %s 0x%08X..0x%08X ===" % (label,a1,a2))
    for i in md.disasm(bytes(IMG[a1-BASE:a2-BASE]), a1):
        print("   0x%08X  %-8s %s" % (i.address,i.mnemonic,i.op_str))
    print()
dis(0x027073EC, 0x02707430, "输出函数 0x027073EC")
dis(0x0273D6D0, 0x0273D710, "格式化函数 0x0273D6D0")
# 0x027DAF00 末尾那段（看它把结果送哪儿）
for i in md.disasm(bytes(IMG[0x027DB340-BASE:0x027DB380-BASE]), 0x027DB340):
    print("   0x%08X  %-8s %s" % (i.address,i.mnemonic,i.op_str))
