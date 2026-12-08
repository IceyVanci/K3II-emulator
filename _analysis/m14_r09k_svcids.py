
# -*- coding: utf-8 -*-
"""m14_r09k —— 从各 syscall 包装里读出服务号（r1 的字面量），生成「稳态用到的 syscall 表」。"""
import sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read(); BASE=0x02000000
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
def word(a): return struct.unpack_from("<I", IMG, a-BASE)[0]
def u16(a): return struct.unpack_from("<H", IMG, a-BASE)[0]

STARTS=[0x027B15DC, 0x027B1610, 0x027B1638, 0x027DB350]
# 0x024C46xx 两处：向前找包装起点（push {r3,lr} 且 12 字节内有 ldr r1,[pc]）
for target in (0x024C46DC, 0x024C4708):
    for k in range(4, 0x40, 4):
        a=target-k
        if (word(a) & 0xFFFF0000)==0xE92D0000 and (word(a) & 0x4000):
            STARTS.append(a); break
print("%-12s %-10s %s" % ("包装起点", "服务号", "说明"))
for st in sorted(set(STARTS)):
    svc=None; litaddr=None
    for i in md.disasm(bytes(IMG[st-BASE:st+0x30-BASE]), st):
        if i.mnemonic=="ldr" and i.op_str.startswith("r1, [pc, #"):
            imm=int(i.op_str.split("#")[1].rstrip("]"),16)
            litaddr=i.address+8+imm
            svc=word(litaddr)
            break
    print("0x%08X   %-10s (字面量@0x%08X)" % (st, ("0x%X"%svc) if svc is not None else "-", litaddr or 0))
print()
print("=== 顺带：0x02707380 put_char 的设备基址 ===")
imm=None
for i in md.disasm(bytes(IMG[0x02707380-BASE:0x027073A0-BASE]), 0x02707380):
    if i.mnemonic=="ldr" and i.op_str.startswith("r1, [pc, #"):
        imm=int(i.op_str.split("#")[1].rstrip("]"),16); litaddr=i.address+8+imm
        print("  字面量@0x%08X = 0x%08X" % (litaddr, word(litaddr)))
        break
