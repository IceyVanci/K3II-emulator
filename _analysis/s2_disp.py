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

print("===== 调用点 0x02152038 附近 =====")
for ins in md.disasm(IMG[0x02151FA0-BASE:0x02152060-BASE], 0x02151FA0):
    print("  0x%08X  %-8s %s"%(ins.address,ins.mnemonic,ins.op_str))

print("\n===== 0x02151F00..0x02152100 内所有 push 入口 =====")
ents=[]
for ins in md.disasm(IMG[0x02151F00-BASE:0x02152100-BASE], 0x02151F00):
    if ins.mnemonic=="push": ents.append(ins.address)
for e in ents:
    v=callers.get(e,[])
    print("   入口 0x%08X  BL 调用者 %d: %s"%(e,len(v),[hex(x) for x in v[:12]]))
