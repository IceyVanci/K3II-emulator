
# -*- coding: utf-8 -*-
"""m16_svc_dispatch —— 从异常向量进 SVC 处理，找到「服务号 -> 处理函数」的分派。"""
import sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read(); BASE=0x02000000
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
print("=== 向量表 0x02000000..0x02000040 ===")
for i in md.disasm(bytes(IMG[0:0x40]), 0x02000000):
    print("   0x%08X  %-8s %s" % (i.address,i.mnemonic,i.op_str))
print()
print("=== SVC 向量目标（0x02000008 处指令）===")
w=struct.unpack_from("<I", IMG, 0x08)[0]
print("   word@0x02000008 = 0x%08X" % w)
print()
print("=== 0x02000040..0x020000C0 ===")
for i in md.disasm(bytes(IMG[0x40:0xC0]), 0x02000040):
    print("   0x%08X  %-8s %s" % (i.address,i.mnemonic,i.op_str))
