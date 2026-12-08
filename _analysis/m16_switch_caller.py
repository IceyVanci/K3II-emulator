
# -*- coding: utf-8 -*-
"""m16_switch_caller —— 谁把 0x0213EE24 作为间接调用目标、并把 lr 设成 0x0215203C。"""
import sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read(); BASE=0x02000000; N=len(IMG)
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
def word(a): return struct.unpack_from("<I", IMG, a-BASE)[0]
TARGET_SLOT=0x02152040      # 里面存着 0x0215203C（返回标签）
print("字面量槽 0x%08X = 0x%08X" % (TARGET_SLOT, word(TARGET_SLOT)))
refs=[]
for a in range(0x02000000, 0x02000000+N-4, 4):
    w=word(a)
    if (w & 0xFFFF0000)==0xE59F0000 and (w & 0x800000)==0:   # ldr rX,[pc,#imm12]
        if a+8+(w & 0xFFF)==TARGET_SLOT: refs.append(a)
print("引用该槽的 ldr：", " ".join("0x%08X"%r for r in refs))
print()
print("=== 0x02151F28..0x02151FE0 ===")
for i in md.disasm(bytes(IMG[0x02151F28-BASE:0x02151FE0-BASE]), 0x02151F28):
    print("   0x%08X  %-8s %s" % (i.address,i.mnemonic,i.op_str))
