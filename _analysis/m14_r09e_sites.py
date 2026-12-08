
# -*- coding: utf-8 -*-
"""m14_r09e —— (1) 稳态唯一的 svc 站点 0x02544CB8 上下文；(2) 谁是切换函数的调用点 0x02152038。"""
import sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read(); BASE=0x02000000
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
print("=== (1) 0x02544CB8（稳态唯一 svc #6）周围 ===")
for i in md.disasm(bytes(IMG[0x02544C80-BASE:0x02544CE0-BASE]), 0x02544C80):
    mark = "   <<< svc #6" if i.address==0x02544CB8 else ""
    print("  0x%08X  %-8s %s%s" % (i.address,i.mnemonic,i.op_str,mark))
print()
print("=== (2) 调切换函数的现场 0x02151FA0..0x02152050 ===")
for i in md.disasm(bytes(IMG[0x02151FA0-BASE:0x02152050-BASE]), 0x02151FA0):
    mark = "   <<< 调切换函数（返回地址 0x0215203C）" if i.address==0x02152038 else ""
    print("  0x%08X  %-8s %s%s" % (i.address,i.mnemonic,i.op_str,mark))
