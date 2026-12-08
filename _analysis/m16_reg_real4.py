
# -*- coding: utf-8 -*-
"""m16_reg_real4 —— 4 个真正登记的服务（#8/#9/#17/#40）的入口字段与处理函数 0x02134DD4 在做什么。"""
import os, sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE)
for p in (ROOT,HERE):
    if p not in sys.path: sys.path.insert(0,p)
import profiles
from capstone import *
IMG=open(os.path.join(HERE,"p0_image.bin"),"rb").read(); BASE=0x02000000
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
cpu,_=profiles.build("P-resume"); mu=cpu.mu
def u32(a):
    try: return int.from_bytes(bytes(mu.mem_read(a,4)),"little")
    except Exception: return None
base=u32(u32(0x02135400)+8)
print("真实服务表项完整字段（每项 56 字节 = 14 字）：")
for idx in (8,9,17,40):
    e=base+(idx-1)*56
    words=[u32(e+i*4) for i in range(14)]
    print("  #%-3d 0x%08X: %s" % (idx, e, " ".join("0x%08X"%(w or 0) for w in words)))
print()
print("对比默认桩（#1）：")
e=base+0
print("  #1   0x%08X: %s" % (e, " ".join("0x%08X"%(u32(e+i*4) or 0) for i in range(14))))
print()
print("=== 唯一真处理函数 0x02134DD4 前 0x50 字节 ===")
for i in md.disasm(bytes(IMG[0x02134DD4-BASE:0x02134E30-BASE]), 0x02134DD4):
    print("   0x%08X  %-8s %s" % (i.address,i.mnemonic,i.op_str))
