# -*- coding: utf-8 -*-
import sys, struct, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import *
IMG=open("_analysis/p0_image.bin","rb").read(); BASE=0x02000000
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
N=len(IMG)//4; words=struct.unpack("<%dI"%N, IMG[:N*4])
callers=collections.defaultdict(list)
for i,w in enumerate(words):
    if (w>>25)&0x7!=0b101 or not ((w>>24)&1): continue
    imm=w&0xFFFFFF
    if imm&0x800000: imm-=0x1000000
    a=i*4+BASE; callers[(a+8+imm*4)&0xFFFFFFFF].append(a)
print("== 0x0212A70C =="); print("   ", [hex(x) for x in callers.get(0x0212A70C,[])])
print("== 0x0212A7DC (OR 位 + 唤醒 = 候选 SIGNAL) ==")
for a in callers.get(0x0212A7DC,[]): print("    BL from 0x%08X"%a)
print("== 0x0212A7DC 上下文 ==")
for ins in md.disasm(IMG[0x0212A7DC-BASE:0x0212A7F0-BASE], 0x0212A7DC):
    print("   0x%08X  %-8s %s"%(ins.address,ins.mnemonic,ins.op_str))
# 把 0x0212A70C..0x0212AC00 里所有 push 开头当函数入口
print("\n== 0x0212A6F0..0x0212AC00 的所有函数入口与其调用者 ==")
ents=[]
for ins in md.disasm(IMG[0x0212A6F0-BASE:0x0212AC00-BASE], 0x0212A6F0):
    if ins.mnemonic=="push": ents.append(ins.address)
for e in ents:
    v=callers.get(e,[])
    print("   入口 0x%08X  被 BL %d 次: %s"%(e,len(v),[hex(x) for x in v[:10]]))
